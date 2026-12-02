"""Read UTF-8 PO fields and retain the physical source lines of fragments."""
from bisect import bisect_right
from dataclasses import dataclass, field
import re


class POError(ValueError):
    def __init__(self, line, message):
        super().__init__(message)
        self.line = line


@dataclass
class Field:
    line: int
    pieces: list = field(default_factory=list)
    ends: list = field(default_factory=list)
    lines: list = field(default_factory=list)

    def append(self, text, line):
        self.pieces.append(text)
        self.ends.append((self.ends[-1] if self.ends else 0) + len(text))
        self.lines.append(line)

    @property
    def value(self):
        return ''.join(self.pieces)

    def locate(self, offset):
        return self.lines[bisect_right(self.ends, offset)]


@dataclass
class Entry:
    flags: set = field(default_factory=set)
    refs: list = field(default_factory=list)
    fields: dict = field(default_factory=dict)


FIELD = re.compile(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[(?:0|[1-9][0-9]*)\])?)\s+(.+)')
ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', 'a': '\a', 'v': '\v', 'b': '\b',
           'f': '\f', '"': '"', "'": "'", '?': '?', '\\': '\\'}
STRING = re.compile(r'"(?:[^"\\\x00]|\\.)*"')


def unquote(value, line):
    if not STRING.fullmatch(value):
        raise POError(line, 'expected one double-quoted PO string')
    def unescape(match):
        char = match[0][1]
        if char not in ESCAPES:
            raise POError(line, f'unsupported PO escape {match[0]!r}')
        return ESCAPES[char]
    return re.sub(r'\\.', unescape, value[1:-1])


def validate(entry):
    keys = list(entry.fields)
    if not keys:
        return
    first = entry.fields[keys[0]].line
    start = int(keys[0] == 'msgctxt')
    if keys[start:start+1] != ['msgid']:
        raise POError(first, 'entry must start with msgid after optional msgctxt')
    tail = keys[start+1:]
    if tail[:1] == ['msgid_plural']:
        forms = tail[1:]
        if not forms or any(key != f'msgstr[{i}]' for i, key in enumerate(forms)):
            raise POError(first, 'plural entry needs consecutive msgstr[0], msgstr[1], ...')
    elif tail != ['msgstr']:
        raise POError(first, 'singular entry requires exactly one msgstr')


def read_catalog(text):
    entries = []
    entry = Entry()
    current = None
    obsolete = 0
    def finish():
        nonlocal entry, current
        if entry.fields:
            validate(entry)
            entries.append(entry)
        entry = Entry()
        current = None
    for line, raw in enumerate(text.split('\n'), 1):
        value = raw.strip(' \t\r')
        if not value:
            continue
        if value.startswith('#'):
            if entry.fields:
                finish()
            if value.startswith('#~'):
                if re.match(r'#~\s+msgid\s', value):
                    obsolete += 1
                entry = Entry()
            elif value.startswith(('#,', '#=')):
                entry.flags.update(x.strip() for x in value[2:].split(','))
            elif value.startswith('#:'):
                entry.refs.append(value[2:].strip())
            continue
        if value.startswith('"'):
            if current is None:
                raise POError(line, 'string continuation without a field')
            current.append(unquote(value, line), line)
            continue
        match = FIELD.fullmatch(value)
        if not match:
            raise POError(line, 'unknown PO field or malformed string')
        key, quoted = match.groups()
        if key in ('msgctxt', 'msgid') and any(k.startswith('msgstr') for k in entry.fields):
            finish()
        if key in entry.fields:
            raise POError(line, f'duplicate field {key}')
        current = Field(line)
        entry.fields[key] = current
        current.append(unquote(quoted, line), line)
    finish()
    return entries, obsolete
