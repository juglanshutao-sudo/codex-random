"""Audit fixed-column element sets and export one historical pair per object."""
import argparse
import calendar
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

UTC = timezone.utc
CAT = r"(?: *[0-9]+|[A-HJ-NP-Z][0-9]{4})"
ANGLE = r" *[0-9]{1,3}\.[0-9]{4}"
EXP = r"(?:[ +\-][0-9]{5}[+\-][0-9]| {8})"
FIELDS = {
    '1': [
        (3, 7, 'catalog', CAT), (8, 8, 'classification', '[UCS]'),
        (10, 17, 'designator', r'(?: {8}|[0-9]{5}(?:[A-Z]{1,3} *| *[A-Z]{1,3}))'),
        (19, 32, 'epoch', r'[0-9]{5}\.[0-9]{8}'),
        (34, 43, 'motion derivative', r'[ +\-]\.[0-9]{8}'),
        (45, 52, 'second derivative', EXP), (54, 61, 'BSTAR', EXP),
        (63, 63, 'ephemeris type', '[ 0-9]'), (65, 68, 'set number', r' *[0-9]+')],
    '2': [
        (3, 7, 'catalog', CAT), (9, 16, 'inclination', ANGLE),
        (18, 25, 'ascending node', ANGLE), (27, 33, 'eccentricity', r'[0-9]{7}'),
        (35, 42, 'perigee', ANGLE), (44, 51, 'mean anomaly', ANGLE),
        (53, 63, 'mean motion', r' *[0-9]{1,2}\.[0-9]{8}'),
        (64, 68, 'revolution', r' *[0-9]+')]
}
SPACES = {'1': (2, 9, 18, 33, 44, 53, 62, 64), '2': (2, 8, 17, 26, 34, 43, 52)}


def iso(moment):
    return moment.isoformat().replace('+00:00', 'Z')


def cutoff(text):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])', text):
        raise argparse.ArgumentTypeError('use an ISO timestamp with seconds and Z or ±HH:MM')
    try:
        return datetime.fromisoformat(text.replace('Z', '+00:00')).astimezone(UTC)
    except (ValueError, OverflowError) as err:
        raise argparse.ArgumentTypeError(str(err)) from err


def epoch(field):
    yy, day, fraction = int(field[:2]), int(field[2:5]), int(field[6:])
    year = 1900 + yy if yy >= 57 else 2000 + yy
    if day > 365 + calendar.isleap(year):
        raise ValueError(f'columns 21–23: day {day} outside {year}')
    # NORAD day 000 denotes the day before January 1; one last-place unit is 864 µs.
    return datetime(year, 1, 1, tzinfo=UTC) + timedelta(days=day - 1, microseconds=fraction * 864)


def validate(line):
    kind = line[0]
    if len(line) != 69 or not line.isascii():
        raise ValueError(f'expected 69 ASCII columns, observed {len(line)} characters')
    for col in SPACES[kind]:
        if line[col - 1] != ' ':
            raise ValueError(f'column {col}: expected a space')
    for start, stop, name, pattern in FIELDS[kind]:
        if not re.fullmatch(pattern, line[start-1:stop]):
            raise ValueError(f'columns {start}–{stop}: malformed {name}')
    check = sum(int(c) if '0' <= c <= '9' else c == '-' for c in line[:68]) % 10
    if line[68] != str(check):
        raise ValueError(f'column 69: checksum is {line[68]!r}, expected {check}')
    if kind == '1':
        return epoch(line[18:32])
    if float(line[8:16]) > 180:
        raise ValueError('columns 9–16: inclination exceeds 180')
    for start, stop in [(18, 25), (35, 42), (44, 51)]:
        if float(line[start-1:stop]) >= 360:
            raise ValueError(f'columns {start}–{stop}: angle must be below 360')
    if float(line[52:63]) == 0:
        raise ValueError('columns 53–63: mean motion must be positive')


@dataclass(frozen=True)
class Pair:
    path: str
    start: int
    first: str
    second: str
    when: datetime

    @property
    def catalog(self):
        return self.first[2:7].strip().zfill(5)

    def location(self):
        return {'file': self.path, 'lines': [self.start, self.start+1]}


def scan_file(path):
    digest = hashlib.sha256()
    size = 0
    pairs, rejected = [], []
    pending = None
    name = None

    def reject(numbers, code, reason):
        rejected.append({'file': str(path), 'lines': numbers, 'code': code, 'reason': reason})

    with open(path, 'rb') as stream:
        for number, raw in enumerate(stream, 1):
            digest.update(raw)
            size += len(raw)
            raw = raw.removesuffix(b'\n').removesuffix(b'\r')
            line = raw.decode('utf8', 'replace')
            kind = line[:1] if line.startswith(('1 ', '2 ')) else ''
            if name is not None and kind != '1':
                reject([name], 'unattached-name', 'label must immediately precede line 1')
            name = None
            if pending is not None and kind != '2':
                reject([pending[0]], 'missing-line-2', 'next physical line is not line 2')
                pending = None
            if not kind:
                if not line.strip() or line.startswith('#'):
                    continue
                if line.startswith('0 '):
                    label = line[2:]
                    if (1 <= len(label) <= 24 and label.strip()
                            and label.isascii() and label.isprintable()):
                        name = number
                    else:
                        reject([number], 'invalid-name', 'expected 1–24 printable ASCII label characters after 0-space')
                elif (len(line) <= 24 and line.isascii() and line.isprintable()
                      and not line.lstrip().startswith(('1 ', '2 '))):
                    name = number
                else:
                    reject([number], 'unknown-line', 'expected element line, name, comment, or blank')
                continue
            try:
                when = validate(line)
            except ValueError as err:
                reject([number], 'invalid-line', str(err))
                if pending is not None:
                    reject([pending[0]], 'invalid-partner', f'line {number} failed validation')
                    pending = None
                continue
            if kind == '1':
                pending = (number, line, when)
                continue
            if pending is None:
                reject([number], 'orphan-line-2', 'no preceding valid line 1 in this file')
                continue
            first_num, first, when = pending
            pending = None
            if first[2:7] != line[2:7]:
                reject([first_num, number], 'catalog-mismatch', f'{first[2:7]!r} vs {line[2:7]!r}')
                continue
            pairs.append(Pair(str(path), first_num, first, line, when))
    if pending is not None:
        reject([pending[0]], 'missing-line-2', 'file ended before line 2')
    if name is not None:
        reject([name], 'unattached-name', 'file ended after label')
    return pairs, rejected, {'file': str(path), 'bytes': size, 'sha256': digest.hexdigest()}


def scan(path):
    pairs, rejected, _ = scan_file(path)
    return pairs, rejected


def conflict_fields(candidates):
    """Compare validated data fields and attach every witness to its exact source line."""
    differences = []
    for kind, attr in [('1', 'first'), ('2', 'second')]:
        for start, stop, name, _ in FIELDS[kind]:
            witnesses = defaultdict(list)
            for pair in candidates:
                raw_value = getattr(pair, attr)[start - 1:stop]
                witnesses[raw_value].append({'file': pair.path, 'line': pair.start + int(kind) - 1})
            if len(witnesses) > 1:
                differences.append({'element_line': int(kind), 'columns': [start, stop], 'field': name,
                                    'values': [{'raw': raw, 'sources': sources}
                                               for raw, sources in sorted(witnesses.items())]})
    return differences


def audit(paths, as_of):
    by_catalog = defaultdict(list)
    rejected, decisions, selected, sources = [], [], [], []
    for path in paths:
        pairs, errors, source = scan_file(path)
        sources.append(source)
        rejected.extend(errors)
        for pair in pairs:
            by_catalog[pair.catalog].append(pair)
    objects = {}
    for catalog, pairs in sorted(by_catalog.items()):
        eligible = [pair.when for pair in pairs if pair.when <= as_of]
        latest = max(eligible, default=None)
        winners = [pair for pair in pairs if pair.when == latest]
        ambiguous = len({(pair.first, pair.second) for pair in winners}) > 1
        state = 'conflict' if ambiguous else 'selected' if winners else 'future_only'
        obj = {'status': state, 'latest_eligible_epoch': iso(latest) if latest else None}
        objects[catalog] = obj
        if ambiguous:
            obj['conflict_fields'] = conflict_fields(winners)
        elif winners:
            obj['selected_source'] = winners[0].location()
        else:
            obj['first_future_epoch'] = iso(min(pair.when for pair in pairs))
        if winners and not ambiguous:
            selected.append(winners[0])
        for pair in pairs:
            if pair.when > as_of:
                status = 'future'
            elif pair.when < latest:
                status = 'superseded'
            elif ambiguous:
                status = 'conflict'
            elif pair is winners[0]:
                status = 'selected'
            else:
                status = 'duplicate'
            decisions.append(dict(catalog=catalog, epoch=iso(pair.when), status=status, **pair.location()))
    return {'as_of': iso(as_of), 'inputs': [str(p) for p in paths], 'selected': len(selected),
            'sources': sources, 'objects': objects, 'pairs': decisions, 'rejected': rejected}, selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    parser.add_argument('--as-of', required=True, type=cutoff, metavar='ISO-TIME')
    parser.add_argument('--format', choices=('json', 'tle'), default='json')
    args = parser.parse_args()
    try:
        report, selected = audit(args.files, args.as_of)
        if args.format == 'json':
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            for pair in selected:
                print(pair.first, pair.second, sep='\n')
            print(f"{len(selected)} selected; {len(report['rejected'])} input diagnostics. "
                  "Use --format json for all decisions.", file=sys.stderr)
            for state, label in [('conflict', 'conflict'), ('future_only', 'future only')]:
                ids = [key for key, obj in report['objects'].items() if obj['status'] == state]
                if ids:
                    print(f"{len(ids)} {label}: {', '.join(ids)}", file=sys.stderr)
    except OSError as err:
        parser.exit(2, f'{parser.prog}: {err}\n')


if __name__ == '__main__':
    main()
