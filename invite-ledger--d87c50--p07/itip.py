"""Read the restricted iCalendar envelope documented in README.md."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import re

from ledger import InputError, Record

TOKEN = re.compile(r'[A-Za-z0-9-]+\Z')
MAILTO = re.compile(r'mailto:([^@\s<>]+)@([^@\s<>]+)\Z', re.I | re.ASCII)
TEXT_FIELDS = {'UID', 'SUMMARY', 'DESCRIPTION', 'LOCATION', 'COMMENT', 'CONTACT'}


def split_unquoted(s, delimiter, once=False):
    chunks = []
    start = 0
    quoted = False
    for i, char in enumerate(s):
        if char == '"':
            quoted = not quoted
        elif not quoted and char == delimiter:
            chunks.append(s[start:i])
            start = i + 1
            if once:
                return [*chunks, s[start:]]
    if quoted:
        raise InputError('unclosed quoted parameter')
    return [*chunks, s[start:]]


@dataclass
class Property:
    name: str
    params: dict[str, str]
    value: str

    def line(self):
        header = self.name + ''.join(f';{k}={v}' for k, v in sorted(self.params.items()))
        return f'{header}:{self.value}'


def content_line(line):
    parts = split_unquoted(line, ':', once=True)
    if len(parts) != 2:
        raise InputError('expected a content line with a colon')
    header, value = parts
    name, *fields = split_unquoted(header, ';')
    if not TOKEN.fullmatch(name):
        raise InputError('invalid property name')
    params = {}
    for field in fields:
        key, sep, raw = field.partition('=')
        key = key.upper()
        if not sep or not TOKEN.fullmatch(key) or key in params or not raw:
            raise InputError(f'invalid or repeated parameter on {name}')
        if raw.count('"') and not all(
                re.fullmatch(r'"[^"]*"|[^":;,]+', v)
                for v in split_unquoted(raw, ',')):
            raise InputError(f'invalid quoted parameter on {name}')
        if key in {'TZID', 'ENCODING', 'RANGE'}:
            raise InputError(f'{key} on {name} is outside the supported profile')
        if key == 'VALUE':
            raw = raw.strip('"').upper()
        params[key] = raw
    return Property(name.upper(), params, value)


def unfold(data):
    # RFC 5545 unfolding must precede UTF-8 decoding, even across a code point.
    physical = data.replace(b'\r\n', b'\n').split(b'\n')
    if physical[-1] == b'':
        physical.pop()
    logical = []
    for number, line in enumerate(physical, 1):
        if b'\r' in line or any(b < 32 and b != 9 for b in line) or b'\x7f' in line:
            raise InputError(f'line {number}: invalid control character')
        if line.startswith((b' ', b'\t')):
            if not logical:
                raise InputError('a folded line needs a preceding line')
            logical[-1][1].extend(line[1:])
        else:
            logical.append((number, bytearray(line)))
    for number, line in logical:
        try:
            yield content_line(line.decode('utf-8'))
        except (UnicodeDecodeError, InputError) as exc:
            raise InputError(f'line {number}: {exc}') from exc


def envelope(data):
    calendar = defaultdict(list)
    events = []
    stack = []
    seen_calendar = False
    for p in unfold(data):
        if p.name in {'BEGIN', 'END'}:
            component = p.value.upper()
            if p.params:
                raise InputError('component boundary with parameters')
            if p.name == 'END':
                if not stack or stack.pop() != component:
                    raise InputError(f'unmatched END:{component}')
            elif component == 'VCALENDAR' and not stack and not seen_calendar:
                stack.append(component)
                seen_calendar = True
            elif component == 'VEVENT' and stack == ['VCALENDAR']:
                stack.append(component)
                events.append(defaultdict(list))
            else:
                raise InputError(f'unsupported or repeated component: {component}')
        elif stack:
            (events[-1] if stack[-1] == 'VEVENT' else calendar)[p.name].append(p)
        else:
            raise InputError('property outside VCALENDAR')
    if stack or not events:
        raise InputError('expected a complete VCALENDAR with at least one VEVENT')
    return calendar, events


def one(fields, name, required=False):
    values = fields.get(name, [])
    if len(values) > 1 or (required and not values):
        raise InputError(f'expected one {name}')
    return values[0] if values else None


def plain(p, allowed=()):
    unexpected = p.params.keys() - set(allowed)
    if unexpected:
        raise InputError(f"unsupported {p.name} parameters: {', '.join(sorted(unexpected))}")
    return p.value


def typed_date(p):
    value = plain(p, ('VALUE',)).upper()
    declared = p.params.get('VALUE', 'DATE-TIME')
    if declared == 'DATE':
        kind, pattern, fmt = 'DATE', r'[0-9]{8}', '%Y%m%d'
    elif declared == 'DATE-TIME':
        suffix = 'Z' if value.endswith('Z') else ''
        kind = 'UTC' if suffix else 'FLOATING'
        pattern, fmt = r'[0-9]{8}T[0-9]{6}' + suffix, '%Y%m%dT%H%M%S' + suffix
    else:
        raise InputError(f'unsupported {p.name} VALUE={declared}')
    try:
        if not re.fullmatch(pattern, value):
            raise ValueError()
        datetime.strptime(value, fmt)
    except ValueError:
        raise InputError(f'invalid {p.name} {kind} value: {value!r}') from None
    return kind, value


def unescape(value):
    escapes = {'n': '\n', 'N': '\n', '\\': '\\', ',': ',', ';': ';'}
    def decode(match):
        if match[1] not in escapes:
            raise InputError(f'invalid TEXT escape {match[0]!r}')
        return escapes[match[1]]
    return re.sub(r'\\(.|$)', decode, value)


def parse_message(data, source):
    cal, events = envelope(data)
    if plain(one(cal, 'VERSION', True)) != '2.0':
        raise InputError('expected VERSION:2.0')
    method = plain(one(cal, 'METHOD', True)).upper()
    if method not in {'REQUEST', 'CANCEL'}:
        raise InputError(f'unsupported METHOD:{method}')
    scale = one(cal, 'CALSCALE')
    if scale and plain(scale).upper() != 'GREGORIAN':
        raise InputError('only Gregorian calendars are supported')

    records = []
    identities = set()
    for index, event in enumerate(events, 1):
        try:
            record = parse_event(event, method, source, index)
            if records and record.uid != records[0].uid:
                raise InputError('all VEVENT components in a scheduling message must share one UID')
            if record.recurrence in identities:
                raise InputError('repeated master or occurrence identity in one scheduling message')
        except InputError as exc:
            raise InputError(f'VEVENT[{index}]: {exc}') from exc
        records.append(record)
        identities.add(record.recurrence)
    return records


def parse(data, source):
    """Read the original one-record API, preserving its return type."""
    records = parse_message(data, source)
    if len(records) != 1:
        raise InputError('single-record reader received multiple VEVENTs')
    return records[0]


def parse_event(event, method, source, index):
    uid = unescape(plain(one(event, 'UID', True)))
    if not uid.strip():
        raise InputError('UID is empty')
    org = one(event, 'ORGANIZER', True)
    actor = MAILTO.fullmatch(plain(org, ('CN', 'LANGUAGE')))
    if not actor:
        raise InputError('expected an organizer mailto address')
    organizer = f'mailto:{actor[1]}@{actor[2].lower()}'
    org.value = organizer
    seq = one(event, 'SEQUENCE', method == 'CANCEL')
    number = plain(seq) if seq else '0'
    digits = number.removeprefix('+').lstrip('0') or '0'
    if not re.fullmatch(r'\+?[0-9]+', number) or len(digits) > 10 or int(digits) > 2147483647:
        raise InputError(f'invalid SEQUENCE: {number!r}')
    kind, stamp = typed_date(one(event, 'DTSTAMP', True))
    if kind != 'UTC':
        raise InputError('DTSTAMP must be a UTC DATE-TIME')
    rid = one(event, 'RECURRENCE-ID')
    recurrence = typed_date(rid) if rid else None
    start = one(event, 'DTSTART', method == 'REQUEST')
    start_kind = typed_date(start)[0] if start else None
    end = one(event, 'DTEND')
    if end:
        typed_date(end)
    status = one(event, 'STATUS')
    if status:
        status.value = plain(status).upper()
        valid = {'TENTATIVE', 'CONFIRMED'} if method == 'REQUEST' else {'CANCELLED'}
        if status.value not in valid:
            raise InputError(f'STATUS:{status.value} is incompatible with METHOD:{method}')
    summary = one(event, 'SUMMARY')
    title = unescape(summary.value) if summary else None
    # Keep all ancillary event fields in the equivalence test: a location-only
    # edit is a conflict too. Key and rank have already been normalized above.
    excluded = {'UID', 'RECURRENCE-ID', 'SEQUENCE', 'DTSTAMP'}
    payload = []
    for name in sorted(event.keys() - excluded):
        for p in event[name]:
            if name in TEXT_FIELDS:
                text = unescape(p.value)
                p.value = (text.replace('\\', '\\\\').replace('\n', '\\n')
                           .replace(',', '\\,').replace(';', '\\;'))
            payload.append(p.line())
    return Record(uid, recurrence, organizer, int(digits), stamp, method, tuple(sorted(payload)), title, source, start_kind, index)
