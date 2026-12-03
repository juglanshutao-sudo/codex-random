#!/usr/bin/env python3
"""Audit date facets of MARC21 Slim bibliographic records."""
import argparse
from bisect import bisect_left, bisect_right
import calendar
import csv
from functools import lru_cache
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from xml.etree import ElementTree as ET

NS = '{http://www.loc.gov/MARC21/slim}'
DUAL = {'r': ('reissue', 'original'), 't': ('publication', 'copyright'),
        'p': ('distribution', 'production')}
SPAN = {'i': 'collection-inclusive', 'k': 'collection-bulk', 'm': 'multipart-or-execution',
        'c': 'serial', 'd': 'serial', 'u': 'serial'}
ROLES = sorted({'single', 'detailed', 'uncertain-single', *SPAN.values(),
                *(role for pair in DUAL.values() for role in pair)})
ALL_YEARS = range(1, 10000)
BLANK = '    '
FIELDS = ['record', 'id', 'type', 'date1', 'date2', 'role', 'kind', 'positions',
          'start_min', 'start_max', 'end_min', 'end_max', 'end_state', 'verdict',
          'compatible_year_count', 'overlap_example', 'disjoint_example', 'raw008']


@lru_cache(maxsize=256)
def year_choices(value):
    if value == '9999':
        raise ValueError('9999 reserved for open Date 2 of c/m')
    if value in ('uuuu', '||||'):
        return ALL_YEARS
    if not re.fullmatch('[0-9u]{4}', value):
        raise ValueError(f'invalid year {value!r}')
    years = tuple(y for digits in product(*['0123456789' if c == 'u' else c for c in value])
                  if (y := int(''.join(digits))) > 0)
    if not years:
        raise ValueError('year 0000 outside common era')
    return years


def missing(value):
    return value in ('uuuu', '||||')


def point(role, pos, value, window, detail=None):
    years = year_choices(value)
    if detail is not None:
        years = compatible_years(years, detail)
    a, b = window
    if missing(value) and len(years) == len(ALL_YEARS):
        return dict(role=role, kind='point', positions=pos, verdict='unknown',
                    end_state='uncoded' if value == '||||' else 'unknown-year')
    return dict(role=role, kind='point', positions=pos, start_min=years[0],
                start_max=years[-1], end_state='single', **year_evidence(years, a, b))


def year_evidence(years, a, b):
    index = bisect_left(years, a)
    inside = years[index] if index < len(years) and years[index] <= b else None
    outside = years[0] if years[0] < a else years[-1] if years[-1] > b else None
    return dict(compatible_year_count=len(years), **witnesses(inside, outside))


def witnesses(inside, outside):
    if inside is None:
        verdict = 'miss'
    elif outside is None:
        verdict = 'hit'
    else:
        verdict = 'possible'
    return dict(verdict=verdict, overlap_example=inside, disjoint_example=outside)



def interval(code, first, last, window):
    a, b = window
    starts = year_choices(first)
    open_end = code in 'cm' and last == '9999'
    if code == 'c' and not open_end and last != '||||':
        raise ValueError('currently published serial requires 9999 end')
    if code == 'u' and last not in ('uuuu', '||||'):
        raise ValueError('serial with unknown status requires unknown end')
    if last == '9999' and not open_end:
        raise ValueError('unexpected open-end sentinel')
    ends = ALL_YEARS if open_end else year_choices(last)
    if starts[0] > ends[-1]:
        raise ValueError('earliest start exceeds latest end')
    # Condition the two endpoint domains on start <= end before querying.
    start_max = starts[bisect_right(starts, ends[-1]) - 1]
    end_min = ends[bisect_left(ends, starts[0])]
    uncertain_point = code == 'q'
    end_state = ('open' if open_end else 'uncoded' if last == '||||' else
                 'unknown-end' if last == 'uuuu' else 'bounded')
    if missing(first) and (missing(last) or open_end):
        evidence = dict(verdict='unknown')
    elif uncertain_point:
        evidence = year_evidence(range(starts[0], ends[-1] + 1), a, b)
    else:
        # Pick realizable endpoint pairs as certificates for each alternative.
        inside = outside = None
        if starts[0] <= b and ends[-1] >= a:
            witness_end = ends[bisect_left(ends, max(starts[0], a))]
            inside = f'{starts[0]}..{witness_end}'
        if end_min < a:
            outside = f'{starts[0]}..{end_min}'
        elif start_max > b:
            witness_end = ends[bisect_left(ends, start_max)]
            outside = f'{start_max}..{witness_end}'
        evidence = witnesses(inside, outside)
    return dict(role='uncertain-single' if uncertain_point else SPAN[code],
                kind='possible-single-year' if uncertain_point else 'coverage-span',
                positions='07-10+11-14', start_min=None if missing(first) else starts[0],
                start_max=None if missing(first) else start_max,
                end_min=None if open_end or missing(last) else end_min,
                end_max=None if open_end or missing(last) else ends[-1],
                end_state=end_state, **evidence)


def compatible_years(years, detail):
    if detail == '||||':
        return years
    month, day = detail[:2], detail[2:]
    if not re.fullmatch('[0-9]{2}', month) or not (1 <= int(month) <= 12):
        raise ValueError(f'invalid detailed month {month!r}')
    if day in ('uu', '  '):
        return years
    if not re.fullmatch('[0-9]{2}', day):
        raise ValueError(f'invalid detailed day {day!r}')
    month_number, day_number = int(month), int(day)
    valid = tuple(y for y in years if 1 <= day_number <= calendar.monthrange(y, month_number)[1])
    if not valid:
        raise ValueError(f'impossible month/day {detail!r}')
    return valid


def interpret(raw, window):
    code, first, last = raw[6], raw[7:11], raw[11:15]
    if code in DUAL:
        return [point(role, pos, value, window) for role, pos, value
                in zip(DUAL[code], ('07-10', '11-14'), (first, last))]
    if code in SPAN or code == 'q':
        return [interval(code, first, last, window)]
    if code in ('s', 'e'):
        if code == 's' and last not in (BLANK, '||||'):
            raise ValueError('unexpected Date 2 for single-year record')
        if code == 'e':
            return [point('detailed', '07-10+11-14', first, window, last)]
        return [point('single', '07-10', first, window)]
    if code not in ('b', 'n', '|'):
        raise ValueError(f'unrecognized date type {code!r}')
    allowed = {'b': (BLANK, '||||'), 'n': ('uuuu', '||||')}
    for value in (first, last):
        if code in allowed and value not in allowed[code]:
            raise ValueError(f'unexpected date {value!r} for type {code}')
        if code == '|' and value != BLANK:
            year_choices(value)
    return [dict(role='unassigned', kind={'b': 'includes-BCE', 'n': 'dates-unknown',
                                         '|': 'type-uncoded'}[code],
                 positions='06+07-10+11-14', verdict='unknown')]


def collect(record, ordinal, role, window):
    controls = record.findall(NS + 'controlfield')
    ids = [f.text or '' for f in controls if f.get('tag') == '001']
    fields = [f.text or '' for f in controls if f.get('tag') == '008']
    problems, rows = [], []
    identity = ids[0] if len(ids) == 1 else None
    if len(ids) != 1 or not identity.strip():
        problems.append('expected one nonempty 001')
    if record.get('type', 'Bibliographic') != 'Bibliographic':
        problems.append('non-bibliographic record type')
    elif len(fields) != 1:
        problems.append(f'expected one 008, found {len(fields)}')
    elif len(fields[0]) != 40 or not fields[0].isascii() or not fields[0].isprintable():
        problems.append('008 requires 40 printable ASCII characters')
    else:
        raw = fields[0]
        try:
            for fact in interpret(raw, window):
                rows.append(dict(record=ordinal, id=identity, type=raw[6], date1=raw[7:11],
                                 date2=raw[11:15], raw008=raw, **fact))
            if raw[6] in ('p', 'r') and not missing(raw[7:11]) and not missing(raw[11:15]):
                if rows[0]['start_max'] < rows[1]['start_min']:
                    problems.append('release or reissue predates production or original; inspect source')
        except ValueError as exc:
            problems.append(str(exc))
    states = {row['verdict'] for row in rows if role in ('any', row['role']) or row['role'] == 'unassigned'}
    verdict = next((v for v in ('hit', 'possible', 'unknown', 'miss') if v in states),
                   'not-applicable' if rows else 'unknown')
    evidence = dict(record=ordinal, id=identity, identifiers=ids, raw008=fields,
                    dates=[{'type': v[6:7], 'date1': v[7:11], 'date2': v[11:15]} for v in fields],
                    verdict=verdict, problems=problems)
    return evidence, rows


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def report(args):
    data = args.input.read_bytes()
    root = ET.fromstring(data)
    if root.tag == NS + 'record':
        records = [root]
    elif root.tag == NS + 'collection' and all(e.tag == NS + 'record' for e in root):
        records = list(root)
    else:
        raise ValueError('expected a MARC21 Slim record or a collection of records')
    if args.out.exists():
        raise ValueError('output directory already exists; choose a new path')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.facets-', dir=args.out.parent))
    try:
        results, issues, selected = [], [], []
        with (staging / 'facets.csv').open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, FIELDS, lineterminator='\n')
            writer.writeheader()
            for ordinal, record in enumerate(records, 1):
                result, rows = collect(record, ordinal, args.role, (args.start, args.end))
                writer.writerows(rows)
                results.append(result)
                if result['problems']:
                    issues.append(result)
                v = result['verdict']
                if v == 'hit' or (v == 'possible' and args.possible == 'include') or (v == 'unknown' and args.unknown == 'include'):
                    selected.append(result)
        dump(staging / 'results.json', results)
        dump(staging / 'anomalies.json', issues)
        dump(staging / 'selected.json', selected)
        summary = dict(sha256=hashlib.sha256(data).hexdigest(), role=args.role, start=args.start,
                       end=args.end, possible=args.possible, unknown=args.unknown, records=len(results),
                       selected=len(selected), anomalies=len(issues),
                       verdicts={v: sum(r['verdict'] == v for r in results)
                                 for v in ('hit', 'possible', 'unknown', 'miss', 'not-applicable')})
        dump(staging / 'summary.json', summary)
        staging.rename(args.out)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(json.dumps(summary, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--start', type=int, required=True, help='inclusive Common Era year')
    parser.add_argument('--end', type=int, required=True)
    parser.add_argument('--role', choices=['any', *ROLES], default='any')
    parser.add_argument('--unknown', choices=['include', 'exclude'], required=True)
    parser.add_argument('--possible', choices=['include', 'exclude'], default='include')
    parser.add_argument('--out', required=True, type=Path, help='new output directory')
    args = parser.parse_args()
    if not 1 <= args.start <= args.end <= 9999:
        parser.error('expected 1 <= start <= end <= 9999')
    try:
        report(args)
    except (ET.ParseError, ValueError, OSError) as exc:
        parser.exit(2, f'facets: {exc}\n')


if __name__ == '__main__':
    main()
