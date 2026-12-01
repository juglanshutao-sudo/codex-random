"""Read field spans so edits leave unrelated PO text intact."""
from dataclasses import dataclass, field
import re

from rules import Diagnostic, Rule, relation


ESC = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\',
       'a': '\a', 'b': '\b', 'f': '\f', 'v': '\v', '?': '?'}
ENC = {v: '\\' + k for k, v in ESC.items() if k != '?'}
DIRECTIVE = re.compile(r'(msgid_plural|msgid|msgctxt|msgstr(?:\[(?:0|[1-9][0-9]{0,3})\])?)[ \t]+(.*)')


def unquote(s):
    if not re.fullmatch(r'"(?:[^"\\\x00-\x08\x0a-\x1f]|\\.)*"', s):
        raise Diagnostic(f"expected PO quoted string, got {s[:60]!r}")

    def replace(match):
        code = match[1]
        if code not in ESC:
            raise Diagnostic(f"unsupported PO escape {match[0]!r}")
        return ESC[code]

    return re.sub(r'\\(.)', replace, s[1:-1])


def quote(s):
    return '"' + ''.join(ENC.get(c, c) for c in s) + '"'


@dataclass
class Field:
    start: int
    end: int
    value: str


@dataclass
class Entry:
    fields: dict = field(default_factory=dict)
    flag_lines: list = field(default_factory=list)

    def get(self, name, fallback=None):
        return self.fields[name].value if name in self.fields else fallback


def entries(lines):
    current = Entry()
    last = None
    for i, line in enumerate(lines):
        s = line.strip(' \t')
        if not s or s.startswith('#'):
            if current.fields:
                yield current
                current = Entry()
            if s.startswith('#,'):
                current.flag_lines.append(i)
            elif not s or s.startswith('#~'):
                current.flag_lines.clear()
            last = None
            continue
        if s.startswith('"'):
            if last is None:
                raise Diagnostic(f"line {i + 1}: continuation without field")
            last.value += unquote(s)
            last.end = i + 1
            continue
        m = DIRECTIVE.fullmatch(s)
        if not m:
            raise Diagnostic(f"line {i + 1}: unsupported PO directive")
        name = m[1]
        if name in ('msgctxt', 'msgid') and any(k.startswith('msgstr') for k in current.fields):
            yield current
            current = Entry()
        if name in current.fields:
            raise Diagnostic(f"line {i + 1}: duplicate {name}")
        last = Field(i, i + 1, unquote(m[2]))
        current.fields[name] = last
    if current.fields:
        yield current


def flags(entry, lines):
    return {x.strip() for i in entry.flag_lines for x in lines[i].strip()[2:].split(',')}


def classify(entry):
    f = list(entry.fields)
    if f[:1] == ['msgctxt']:
        f = f[1:]
    if f[:2] == ['msgid', 'msgid_plural']:
        if not f[2:] or any(not k.startswith('msgstr[') for k in f[2:]):
            raise Diagnostic("plural entry requires indexed translations")
        if not entry.get('msgid') or not entry.get('msgid_plural'):
            raise Diagnostic("plural source must have nonempty ids")
        return 'plural'
    if f != ['msgid', 'msgstr']:
        raise Diagnostic("malformed field order or incomplete singular entry")
    return 'singular'


def header_rule(entry, lines):
    if 'fuzzy' in flags(entry, lines):
        raise Diagnostic("fuzzy catalog header needs review")
    metadata = entry.get('msgstr')
    headers = re.findall(r'^Plural-Forms:[ \t]*(.*)$', metadata, re.I | re.M)
    if len(headers) != 1:
        raise Diagnostic("expected one Plural-Forms header")
    content_type = re.findall(r'^Content-Type:[ \t]*(.*)$', metadata, re.I | re.M)
    if len(content_type) != 1 or not re.search(r'\bcharset\s*=\s*"?utf-8"?(?:\s*;|\s*$)', content_type[0], re.I):
        raise Diagnostic("expected a UTF-8 Content-Type header")
    return Rule.read(headers[0])


def decide(entry, lines, old, new, proof):
    source = {int(k[7:-1]): v for k, v in entry.fields.items() if k.startswith('msgstr[')}
    if max(source) >= old.slots:
        raise Diagnostic(f"{entry.get('msgid')!r}: translation outside old slot range")
    fuzzy = 'fuzzy' in flags(entry, lines)
    decisions = []
    for j in range(new.slots):
        edges = [e for e in proof['edges'] if e['new'] == j]
        candidates = [{"old": e['old'], "least_n": e['least_n'],
                       "text": source[e['old']].value if e['old'] in source else None}
                      for e in edges]
        values = {c['text'] for c in candidates}
        if not edges:
            status = 'unreachable'
        elif fuzzy:
            status = 'source_fuzzy'
        elif None in values or '' in values:
            status = 'source_incomplete'
        elif len(values) != 1:
            status = 'conflict'
        else:
            status = 'copied'
        split = any(sum(e['old'] == c['old'] for e in proof['edges']) > 1 for c in candidates)
        decisions.append({'new': j, 'status': status, 'split_review': split, 'candidates': candidates,
                          'output': candidates[0]['text'] if status == 'copied' else ''})
    needs_fuzzy = any(d['status'] != 'copied' for d in decisions)
    edits = []
    if needs_fuzzy and not fuzzy:
        if entry.flag_lines:
            i = entry.flag_lines[-1]
            edits.append((i, i + 1, [lines[i].rstrip() + ', fuzzy']))
        else:
            i = next(iter(entry.fields.values())).start
            edits.append((i, i, ['#, fuzzy']))
    edits.append((min(v.start for v in source.values()), max(v.end for v in source.values()),
                  [f"msgstr[{d['new']}] " + quote(d['output']) for d in decisions]))
    record = {'context': entry.get('msgctxt'), 'msgid': entry.get('msgid'),
              'msgid_plural': entry.get('msgid_plural'), 'candidate_fuzzy': needs_fuzzy,
              'source_slots': {str(k): v.value for k, v in sorted(source.items())}, 'slots': decisions}
    return edits, record


def migrate(raw, declaration):
    if b'\0' in raw:
        raise Diagnostic("NUL byte in catalog")
    text = raw.decode('utf-8')
    newline = '\r\n' if '\r\n' in text else '\n'
    if '\r' in text.replace('\r\n', '') or (newline == '\r\n' and '\n' in text.replace('\r\n', '')):
        raise Diagnostic("mixed or unsupported line endings")
    lines = text.split(newline)
    parsed = list(entries(lines))
    if not parsed or parsed[0].get('msgid') != '' or parsed[0].get('msgctxt') is not None:
        raise Diagnostic("expected the active catalog header first")
    seen = set()
    for item in parsed:
        classify(item)
        key = item.get('msgctxt'), item.get('msgid')
        if key in seen:
            raise Diagnostic(f"duplicate message key {key!r}")
        seen.add(key)
    head = parsed[0]
    old, new = header_rule(head, lines), Rule.read(declaration)
    proof = relation(old, new)
    meta = head.fields['msgstr']
    updated = re.sub(r'^Plural-Forms:[^\n]*', 'Plural-Forms: ' + new.declaration(),
                     meta.value, flags=re.I | re.M)
    # Escape each metadata line separately to keep the catalog header readable.
    edits = [(meta.start, meta.end,
              ['msgstr ""'] + [quote(s) for s in updated.splitlines(keepends=True)])]
    report = {'old_rule': old.declaration(), 'new_rule': new.declaration(), 'proof': proof, 'entries': []}
    for item in parsed[1:]:
        if 'msgid_plural' in item.fields:
            patches, record = decide(item, lines, old, new, proof)
            edits.extend(patches)
            report['entries'].append(record)
    for start, stop, replacement in sorted(edits, key=lambda patch: patch[:2], reverse=True):
        lines[start:stop] = replacement
    return newline.join(lines).encode('utf-8'), report
