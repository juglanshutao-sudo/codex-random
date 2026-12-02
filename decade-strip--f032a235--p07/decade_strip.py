#!/usr/bin/env python3
"""Decode and rebuild fixed-width Tucson ring-width archives."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal

STEPS = {999: '0.01', -9999: '0.001'}
FIELDS = ['series', 'year', 'status', 'width_mm', 'step_mm',
          'source_line', 'source_column', 'source_token']
SCHEMA = 'decade-strip/1'


class Invalid(ValueError):
    pass


@dataclass(frozen=True)
class Cell:
    year: int
    value: int | None
    line: int
    column: int


def location(cell):
    return f'line {cell.line}, column {cell.column}'


def valid_id(value):
    return bool(re.fullmatch(r'[!-~](?:[ -~]{0,6}[!-~])?', value))


def read_record(line, n, year_layout):
    if '\t' in line or any(ord(c) < 32 or ord(c) > 126 for c in line):
        raise Invalid(f'line {n}: data record must use printable ASCII; tabs change column positions')
    wide = re.fullmatch(r'-[0-9]{4}', line[7:12]) is not None
    if wide and year_layout == 'strict':
        raise Invalid(f"line {n}, column 8: ambiguous series or five-column BCE year; choose --year-layout bce or four")
    split = 7 if wide and year_layout == 'bce' else 8
    core = line[:split].strip()
    stamp = line[split:12].strip()
    if not valid_id(core) or not re.fullmatch(r'-?[0-9]+', stamp):
        raise Invalid(f'line {n}, columns 1–12: expected series and four-column year; use --header-lines for a preamble')
    year = int(stamp)
    tail = line[12:].rstrip(' ')
    if not tail:
        raise Invalid(f'line {n}, column 13: expected a measurement or stop code')
    cells = []
    for pos in range(0, len(tail), 6):
        token = tail[pos:pos + 6].strip()
        if token and not re.fullmatch(r'-?[0-9]+', token):
            raise Invalid(f'line {n}, column {13 + pos}: invalid I6 field {token!r}')
        cells.append(Cell(year + pos // 6, int(token) if token else None, n, 13 + pos))
    return core, cells


def decode(source, header_lines=0, year_layout='strict'):
    if header_lines < 0:
        raise Invalid('header line count must be nonnegative')
    # Latin-1 preserves arbitrary single-byte characters in an explicitly retained header.
    lines = source.decode('latin-1').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    if header_lines >= len(lines):
        raise Invalid('header consumes all data')
    groups = {}
    current = None
    for n, line in enumerate(lines[header_lines:], header_lines + 1):
        if not line.strip(' '):
            continue
        core, cells = read_record(line, n, year_layout)
        if core != current and core in groups:
            raise Invalid(f'line {n}: series {core!r} reappears after another series')
        groups.setdefault(core, []).append(cells)
        current = core
    if not groups:
        raise Invalid('no series')
    series_info = {}
    rows = []
    for core, records in groups.items():
        marker = records[-1][-1]
        if marker.value not in STEPS:
            raise Invalid(f'{core}, {location(marker)}: no terminal 999 or -9999; unit is unknown')
        step = STEPS[marker.value]
        series_info[core] = {'step_mm': step, 'stop': marker.value,
                             'stop_line': marker.line, 'stop_column': marker.column}
        previous = None
        for record in records:
            is_final = record is records[-1]
            values = record[:-1] if is_final else record
            first = record[0]
            if len(values) > 10 - first.year % 10:
                raise Invalid(f'{core}, {location(first)}: measurements run past decade boundary')
            if previous is not None:
                if first.year <= previous:
                    raise Invalid(f'{core}, {location(first)}: year {first.year} overlaps or reverses earlier record')
                for year in range(previous + 1, first.year):
                    rows.append(dict(zip(FIELDS, (core, year, 'missing', '', step, first.line, '', '(gap)'))))
            for cell in values:
                if cell.value == -9999 or (cell.value == 999 and marker.value == 999):
                    raise Invalid(f'{core}, {location(cell)}: interior {cell.value} conflicts with stop code; confirm source and precision')
                missing = cell.value is None or cell.value < 0
                width = '' if missing else str(Decimal(step) * cell.value)
                raw = cell.value if cell.value is not None else '(blank)'
                rows.append(dict(zip(FIELDS, (core, cell.year, 'missing' if missing else 'observed',
                                              width, step, cell.line, cell.column, raw))))
                previous = cell.year
        if previous is None:
            raise Invalid(f'{core}, {location(marker)}: stop without observations')
    meta = {'schema': SCHEMA, 'source_sha256': hashlib.sha256(source).hexdigest(),
            'headers': lines[:header_lines], 'series': series_info}
    if year_layout != 'strict':
        meta['year_layout'] = year_layout
    return meta, rows


def editable(rows, units, year_layout='strict'):
    data = {core: [] for core in units}
    for n, row in enumerate(rows, 2):
        core = row['series']
        if core not in units:
            raise Invalid(f'CSV row {n}: unknown series {core!r}')
        step = units[core]['step_mm']
        if row['step_mm'] != step:
            raise Invalid(f'CSV row {n}: series requires step_mm={step}')
        stamp, value = row['year'], row['width_mm']
        if not re.fullmatch(r'-?[0-9]{1,4}', stamp) or not (-9999 if year_layout=='bce' and len(core)<=7 else -999) <= int(stamp) <= 9999:
            raise Invalid(f'CSV row {n}: year outside the four-column profile or selected BCE layout')
        year = int(stamp)
        if row['status'] == 'missing' and value == '':
            ticks = None
        elif row['status'] == 'observed' and re.fullmatch(r'[0-9]{1,6}(?:\.[0-9]{1,3})?', value):
            scaled = Decimal(value) / Decimal(step)
            if scaled != int(scaled) or scaled > 999999:
                raise Invalid(f'CSV row {n}: {value} mm cannot be represented at {step} mm in six columns')
            ticks = int(scaled)
            if ticks == 999 and step == '0.01':
                raise Invalid(f'CSV row {n}: 9.99 mm conflicts with the 999 stop marker at 0.01 mm')
        else:
            raise Invalid(f'CSV row {n}: observed needs nonnegative decimal mm; missing needs an empty width_mm')
        data[core].append((year, ticks))
    for core, observations in data.items():
        observations.sort(key=lambda pair: pair[0])
        if not observations:
            raise Invalid(f'CSV: no annual rows for {core}')
        for (last, _), (year, _) in zip(observations, observations[1:]):
            if year != last + 1:
                raise Invalid(f'{core}: expected year {last + 1}, found {year}; represent a gap with missing rows')
    return data


def load_bundle(folder):
    meta_path = folder / 'archive.json'
    try:
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
        if meta['schema'] != SCHEMA or not isinstance(meta['headers'], list):
            raise Invalid('archive.json: unsupported archive schema')
        source = (folder / 'source.rwl').read_bytes()
        if hashlib.sha256(source).hexdigest() != meta['source_sha256']:
            raise Invalid('source.rwl: SHA-256 differs from archive.json')
        baseline, original_rows = decode(source, len(meta['headers']), meta.get('year_layout','strict'))
        if baseline != meta:
            raise Invalid('archive.json differs from the source record; edit observations.csv')
    except (KeyError, TypeError, json.JSONDecodeError) as err:
        raise Invalid(f'{meta_path}: invalid metadata ({err})') from err
    with (folder / 'observations.csv').open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != FIELDS:
            raise Invalid(f'CSV: expected columns {", ".join(FIELDS)}')
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise Invalid('CSV: row field count differs from header')
        observations = editable(rows, meta['series'], meta.get('year_layout','strict'))
        originals = {(r['series'], r['year']): r for r in original_rows}
        for number, row in enumerate(rows, 2):
            key = (row['series'], int(row['year']))
            origin = originals.get(key, {'source_line':'', 'source_column':'', 'source_token':'(new)'})
            for field in ('source_line', 'source_column', 'source_token'):
                if row[field] != str(origin[field]):
                    raise Invalid(f'CSV row {number} ({key[0]} {key[1]}): {field} expected {origin[field]!r}, found {row[field]!r}')
        return meta, observations


def encode(meta, data):
    result = meta['headers'].copy()
    def record(core, year, cells):
        head = f'{core:<7}{year:5}' if year < -999 else f'{core:<8}{year:4}'
        return head + ''.join(f'{v:6}' for v in cells)

    for core, observations in data.items():
        start = observations[0][0]
        cells = []
        for year, ticks in observations:
            if cells and year % 10 == 0:
                result.append(record(core,start,cells))
                start, cells = year, []
            cells.append(-999 if ticks is None else ticks)
        if year % 10 == 9 and year < 9999:
            result.append(record(core,start,cells))
            start, cells = year + 1, []
        cells.append(meta['series'][core]['stop'])
        result.append(record(core,start,cells))
    return ('\n'.join(result) + '\n').encode('latin-1')


def compare(meta, expected, raw):
    actual_meta, rows = decode(raw, len(meta['headers']), meta.get('year_layout','strict'))
    if meta['headers'] != actual_meta['headers']:
        raise Invalid('preamble differs')
    expected_units = {k: v['step_mm'] for k, v in meta['series'].items()}
    if expected_units != {k: v['step_mm'] for k, v in actual_meta['series'].items()}:
        raise Invalid('series identifiers or measurement precision differ')
    actual = {core: {} for core in expected}
    for row in rows:
        ticks = None if row['status'] == 'missing' else int(Decimal(row['width_mm']) / Decimal(row['step_mm']))
        actual[row['series']][row['year']] = ticks
    for core, values in expected.items():
        reference = dict(values)
        for year in sorted(reference.keys() | actual[core].keys()):
            if reference.get(year, 'absent') != actual[core].get(year, 'absent'):
                raise Invalid(f'{core} {year}: CSV ticks={reference.get(year, "absent")}, RWL ticks={actual[core].get(year, "absent")}')


def unpack(source_path, target, header_lines, year_layout='strict'):
    raw = source_path.read_bytes()
    meta, rows = decode(raw, header_lines, year_layout)
    if target.exists():
        raise Invalid(f'output exists: {target}')
    stage = Path(tempfile.mkdtemp(prefix='.decade-strip-', dir=target.parent))
    try:
        (stage / 'source.rwl').write_bytes(raw)
        (stage / 'archive.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        with (stage / 'observations.csv').open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return f'unpacked {len(meta["series"])} series, {len(rows)} annual rows, {sum(r["status"]=="missing" for r in rows)} missing'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    dec = subs.add_parser('unpack', help='create an editable bundle')
    dec.add_argument('source', type=Path)
    dec.add_argument('bundle', type=Path)
    dec.add_argument('--header-lines', type=int, default=0, metavar='N', help='retain N leading physical lines (default 0)')
    dec.add_argument('--year-layout',choices=('strict','four','bce'),default='strict',
                     help="resolve column 8 followed by four digits: strict prompts; four keeps ID; bce reads signed year")
    for cmd, help_text in [('pack', 'write and verify canonical RWL'), ('verify', 'compare RWL to the edited bundle')]:
        sub = subs.add_parser(cmd, help=help_text)
        sub.add_argument('bundle', type=Path)
        sub.add_argument('rwl', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'unpack':
            print(unpack(args.source, args.bundle, args.header_lines, args.year_layout))
            return 0
        meta, data = load_bundle(args.bundle)
        if args.command == 'verify':
            compare(meta, data, args.rwl.read_bytes())
        else:
            raw = encode(meta, data)
            compare(meta, data, raw)
            # Publish a complete new file atomically. Concurrent writers cannot replace a result.
            with tempfile.NamedTemporaryFile(dir=args.rwl.parent, delete=False) as stage:
                tmp = Path(stage.name)
            try:
                tmp.write_bytes(raw)
                os.link(tmp, args.rwl)
            finally:
                tmp.unlink(missing_ok=True)
        print(f'{args.command}: {len(data)} series, {sum(map(len, data.values()))} annual rows verified')
        return 0
    except (Invalid, OSError, UnicodeError, csv.Error) as err:
        print(f'error: {err}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
