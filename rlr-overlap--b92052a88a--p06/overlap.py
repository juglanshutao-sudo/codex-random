"""Select comparable PSMSL Revised Local Reference calendar months."""
import argparse
import calendar
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent
# PSMSL publishes four fractional digits, including trailing zeros.
MIDPOINTS = {f'{(month - 0.5) / 12:.4f}'[2:]: month for month in range(1, 13)}
REASONS = ('absent', 'missing_value', 'missing_days', 'interpolated',
           'attention', 'mtl', 'unknown_flag')


def index(year, month):
    return (year - 1) * 12 + month - 1


def label(key):
    year, month = divmod(key, 12)
    return f'{year + 1:04d}-{month + 1:02d}'


def parse_month(text):
    match = re.fullmatch(r'(\d{4})-(0[1-9]|1[012])', text)
    if not match or not int(match[1]):
        raise ValueError(f'invalid calendar month {text!r}; expected YYYY-MM')
    return index(int(match[1]), int(match[2]))


@dataclass(frozen=True)
class Record:
    level: int
    days: int
    flags: str


@dataclass(frozen=True)
class Rules:
    max_missing_days: int = 0
    allow_interpolated: bool = False
    allow_attention: bool = False
    allow_mtl: bool = False


def read_station(path):
    if path.suffix.lower() != '.rlrdata':
        raise ValueError(f'{path}: expected a monthly .rlrdata file')
    raw = path.read_bytes()
    records = {}
    for line_number, line in enumerate(raw.decode('ascii').splitlines(), 1):
        if not line.strip():
            continue
        where = f'{path.name}, line {line_number}'
        fields = [field.strip() for field in line.split(';')]
        if len(fields) != 4:
            raise ValueError(f'{where}: expected four semicolon-separated fields')
        date, level, days, flags = fields
        match = re.fullmatch(r'(\d{4})\.(\d{4})', date)
        if not match or not int(match[1]) or match[2] not in MIDPOINTS:
            raise ValueError(f'{where}: {date!r} is not a PSMSL monthly midpoint')
        year, month = int(match[1]), MIDPOINTS[match[2]]
        key = index(year, month)
        if key in records:
            raise ValueError(f'{where}: duplicate month {label(key)}')
        if not re.fullmatch(r'-?\d+', level):
            raise ValueError(f'{where}: invalid millimetre value {level!r}')
        if not re.fullmatch(r'\d{1,2}', days):
            raise ValueError(f'{where}: invalid missing-day code {days!r}')
        count = int(days)
        if count != 99 and count > calendar.monthrange(year, month)[1]:
            raise ValueError(f'{where}: {count} missing days in {label(key)}')
        if not re.fullmatch('[0-7]{3}', flags):
            raise ValueError(f'{where}: expected a three-digit octal flag')
        records[key] = Record(int(level), count, flags)
    if not records:
        raise ValueError(f'{path.name}: no monthly records')
    return records, hashlib.sha256(raw).hexdigest()


def exclude(record, rules):
    if record is None:
        return ['absent']
    reasons = []
    if record.level == -99999:
        reasons.append('missing_value')
    if record.days == 99:
        if not rules.allow_interpolated:
            reasons.append('interpolated')
    elif record.days > rules.max_missing_days:
        reasons.append('missing_days')
    bits = int(record.flags, 8)
    if bits & 0o001 and not rules.allow_attention:
        reasons.append('attention')
    if bits & 0o010 and not rules.allow_mtl:
        reasons.append('mtl')
    if bits & ~0o011:
        reasons.append('unknown_flag')
    return reasons


def segments(months):
    runs = []
    for month in months:
        if runs and month == runs[-1][1] + 1:
            runs[-1][1] = month
        else:
            runs.append([month, month])
    return runs


def describe_run(run):
    start, end = run
    return {'start': label(start), 'end': label(end), 'months': end - start + 1}


def analyze(files, start, end, rules, basis):
    if start > end:
        raise ValueError('start month follows end month')
    if not 0 <= rules.max_missing_days <= 31:
        raise ValueError('maximum missing days must be 0 through 31')
    if len(files) < 2:
        raise ValueError('supply at least two monthly station files')
    series, summary = {}, {}
    for path in sorted(files, key=lambda p: p.stem):
        station = path.stem
        if station in series:
            raise ValueError(f'duplicate station name {station!r}; use distinct station IDs')
        records, digest = read_station(path)
        series[station] = records
        summary[station] = {'file': path.name, 'sha256': digest,
                            'coverage': [label(min(records)), label(max(records))],
                            'excluded_months': 0,
                            'reasons': dict.fromkeys(REASONS, 0)}
    common, audit = [], []
    for key in range(start, end + 1):
        entries = {}
        for station, records in series.items():
            record = records.get(key)
            reasons = exclude(record, rules)
            station_summary = summary[station]
            if reasons:
                station_summary['excluded_months'] += 1
                for reason in reasons:
                    station_summary['reasons'][reason] += 1
            entries[station] = {
                'level_mm': record.level if record else None,
                'days_code': record.days if record else None,
                'flag_octal': record.flags if record else None,
                'excluded_by': reasons,
            }
        eligible = all(not row['excluded_by'] for row in entries.values())
        if eligible:
            common.append(key)
        audit.append({'month': label(key), 'common': eligible, 'stations': entries})
    runs = segments(common)
    longest = max(runs, key=lambda r: r[1] - r[0], default=None)
    selected = common if basis == 'all' else (
        list(range(longest[0], longest[1] + 1)) if longest else [])
    baseline = set(selected)
    for station, records in series.items():
        total = sum(records[key].level for key in selected)
        summary[station]['baseline_sum_mm'] = total
        summary[station]['baseline_mean_mm'] = round(total / len(selected), 6) if selected else None
        for key, row in enumerate(audit, start):
            entry = row['stations'][station]
            row['baseline'] = key in baseline
            entry['anomaly_mm'] = (
                round((entry['level_mm'] * len(selected) - total) / len(selected), 6)
                if selected and not entry['excluded_by'] else None
            )
    return {'format_version': 1, 'status': 'ok' if common else 'no_common_months',
            'range': [label(start), label(end)], 'rules': asdict(rules),
            'basis': basis, 'baseline_months': len(selected), 'common_months': len(common),
            'common_runs': [describe_run(run) for run in runs],
            'longest': describe_run(longest) if longest else None,
            'stations': summary, 'calendar': audit}


def write_result(report, stream, fmt):
    if fmt == 'json':
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
        return
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['month', 'station', 'common', 'baseline', 'level_mm', 'days_code',
                     'flag_octal', 'excluded_by', 'baseline_mean_mm', 'anomaly_mm'])
    for month in report['calendar']:
        for station, entry in month['stations'].items():
            writer.writerow([month['month'], station, int(month['common']), int(month['baseline']),
                             entry['level_mm'], entry['days_code'], entry['flag_octal'],
                             '|'.join(entry['excluded_by']), report['stations'][station]['baseline_mean_mm'],
                             entry['anomaly_mm']])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='*', help='two or more monthly .rlrdata files')
    parser.add_argument('--demo', action='store_true', help='use the included 1976–79 US station excerpts')
    parser.add_argument('--start', help='first calendar month inclusive, YYYY-MM')
    parser.add_argument('--end', help='last calendar month inclusive, YYYY-MM')
    parser.add_argument('--basis', choices=['all', 'longest'], required=True,
                        help='use all common months, or the earliest longest unbroken run')
    parser.add_argument('--max-missing-days', type=int, default=0, metavar='N')
    parser.add_argument('--allow-interpolated', action='store_true', help='accept code 99')
    parser.add_argument('--allow-attention', action='store_true', help='accept flag bit 001')
    parser.add_argument('--allow-mtl', action='store_true', help='accept flag bit 010')
    parser.add_argument('--format', choices=['json', 'csv'], default='json')
    parser.add_argument('--output', type=Path, help='save report to file (default stdout)')
    args = parser.parse_args()
    files, start, end = args.files, args.start, args.end
    if args.demo:
        if files:
            parser.error('--demo supplies both files')
        files = [ROOT / 'data' / f'{station}.rlrdata' for station in ('10', '12')]
        start, end = start or '1976-01', end or '1979-12'
    if not start or not end:
        parser.error('provide --start and --end, or use --demo')
    try:
        if args.output and args.output.resolve() in {path.resolve() for path in files}:
            raise ValueError('choose an output path different from station inputs')
        rules = Rules(args.max_missing_days, args.allow_interpolated, args.allow_attention, args.allow_mtl)
        report = analyze(files, parse_month(start), parse_month(end), rules, args.basis)
        if args.output is None:
            write_result(report, sys.stdout, args.format)
        else:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                             dir=args.output.parent, delete=False) as out:
                name = out.name
                try:
                    write_result(report, out, args.format)
                    out.close()
                    os.replace(name, args.output)
                finally:
                    Path(name).unlink(missing_ok=True)
            print(f"{report['common_months']} common months, {report['baseline_months']} in baseline. "
                  f"Saved {args.output}", file=sys.stderr)
    except (ValueError, OSError) as error:
        parser.exit(2, f'overlap: {error}\n')


if __name__ == '__main__':
    main()
