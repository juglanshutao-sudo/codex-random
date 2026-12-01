"""Reader for single-domain, UTF-8 GNU PO files."""
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class Message:
    context: str | None
    source: str
    plural: str | None
    forms: dict
    flags: frozenset
    line: int
    references: tuple


@dataclass
class Catalog:
    entries: dict
    language: str
    plural_count: int | None
    plural_expression: str


FIELD = re.compile(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[(\d+)\])?)\s+(.+)')
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"')
ESCAPES = {'n': 10, 't': 9, 'b': 8, 'f': 12, 'r': 13, 'v': 11, 'a': 7,
           '"': 34, "'": 39, '\\': 92, '?': 63}


def quoted(raw):
    if not TOKEN.fullmatch(raw):
        raise ValueError('expected one double-quoted PO string')
    data = bytearray()
    for match in re.finditer(r'[^\\"]+|\\(?:[0-7]{1,3}|x[0-9A-Fa-f]+|.)', raw[1:-1]):
        token = match[0]
        if token[0] != '\\':
            data.extend(token.encode('utf-8'))
        elif token[1:] in ESCAPES:
            data.append(ESCAPES[token[1:]])
        elif token[1] in '01234567x':
            value = int(token[2:], 16) if token[1] == 'x' else int(token[1:], 8)
            data.append(value)
        else:
            raise ValueError(f'unknown PO escape {token}')
    if 0 in data:
        raise ValueError('embedded NUL in PO string')
    return data


def parse(text, name='<catalog>', template=False):
    entries, fields, flags, refs = {}, {}, set(), []
    header = None
    start = 1
    current = None

    def finish():
        nonlocal header, current
        if fields:
            if 'msgid' not in fields:
                raise ValueError('entry lacks msgid')
            values = {key: val.decode('utf-8') for key, val in fields.items()}
            context, source, plural = (values.get(key) for key in ('msgctxt', 'msgid', 'msgid_plural'))
            forms = {key: val for key, val in values.items() if isinstance(key, int)}
            if plural is None:
                if forms or 'msgstr' not in values:
                    raise ValueError('singular entry requires msgstr')
                forms = {0: values['msgstr']}
            elif 'msgstr' in values or not forms:
                raise ValueError('plural entry requires indexed msgstr')
            if context is None and source == '':
                if header is not None or plural is not None:
                    raise ValueError('duplicate or malformed catalog header')
                header = forms[0]
            else:
                key = (context, source)
                if key in entries:
                    raise ValueError(f'duplicate message {source!r}, first at line {entries[key].line}')
                entries[key] = Message(context, source, plural, forms, frozenset(flags), start, tuple(refs))
        fields.clear()
        flags.clear()
        refs.clear()
        current = None

    try:
        for number, line in enumerate(text.split('\n'), 1):
            line = line.strip()
            if not line or line.startswith('#'):
                if fields:
                    finish()
                if line.startswith('#,'):
                    flags.update(flag.strip() for flag in line[2:].split(','))
                elif line.startswith('#:'):
                    refs.append(line[2:].strip())
                elif not line or line.startswith('#~'):
                    flags.clear()
                    refs.clear()
                continue
            if line.startswith('"'):
                if current is None:
                    raise ValueError('orphan continuation')
                fields[current].extend(quoted(line))
                continue
            match = FIELD.fullmatch(line)
            if not match:
                raise ValueError('unknown or malformed PO directive')
            key, index, literal = match.groups()
            if key in ('msgctxt', 'msgid') and ('msgstr' in fields or any(isinstance(k, int) for k in fields)):
                finish()
            if not fields:
                start = number
            if index is not None:
                key = int(index)
            if key in fields:
                raise ValueError(f'duplicate field {key!r}')
            current = key
            fields[key] = quoted(literal)
        finish()
        if header is None and not entries:
            raise ValueError("no catalog header or active entries")
        metadata = {}
        for line in (header or '').splitlines():
            key, sep, value = line.partition(':')
            if sep:
                metadata[key.strip().lower()] = value.strip()
        charset = re.search(r'charset\s*=\s*([^;\s]+)', metadata.get('content-type',''), re.I)
        if charset and charset[1].upper() not in ({'UTF-8','UTF8','CHARSET'} if template else {'UTF-8','UTF8'}):
            raise ValueError(f'unsupported catalog charset {charset[1]!r} (requires UTF-8)')
        rule = metadata.get('plural-forms', '')
        count = re.search(r'(?:^|;)\s*nplurals\s*=\s*(\d+)\s*(?:;|$)', rule)
        n = int(count[1]) if count else None
        if not template and any(e.plural is not None for e in entries.values()) and (n is None or not 1 <= n <= 32):
            raise ValueError('plural messages require Plural-Forms nplurals in 1..32')
        expression = re.search(r'(?:^|;)\s*plural\s*=\s*([^;]+)', rule)
        return Catalog(entries, metadata.get('language',''), n, expression[1].strip() if expression else '')
    except (ValueError, OverflowError) as exc:
        raise ValueError(f'{name}:{number}: {exc}') from exc


def load(path, template=False):
    return parse(Path(path).read_text(encoding='utf-8-sig'), str(path), template)
