#!/usr/bin/env python3
"""Compare the first WMO thermal tropopause with IGRA level reports."""
import argparse
import csv
from contextlib import contextmanager
from datetime import date
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import zipfile

from igra import open_station, soundings
from thermal import analyze, CEILING, FLOOR

COLUMNS = ['station','date_utc','nominal_hour_utc','numlev','status','lowest_passing_m',
           'reported_heights_m','delta_to_lowest_reported_m','earliest_unresolved_m',
           'earliest_unresolved_reason','probe_status','probe_reason','probe_witness_m',
           'probe_lapse_c_per_km']


@contextmanager
def destination(path):
    if path is None:
        yield sys.stdout
        return
    tmp = NamedTemporaryFile(mode='w',encoding='utf8',newline='',dir=path.parent,
                             prefix='.'+path.name+'.',delete=False)
    name = Path(tmp.name)
    try:
        with tmp:
            yield tmp
        os.replace(name,path)
    finally:
        name.unlink(missing_ok=True)


def small_row(report):
    row = {key:report[key] for key in COLUMNS if key in report}
    unknown = report['first_unresolved'] or {}
    probe = report.get('probe') or {}
    witness = probe.get('witness') or {}
    row.update(reported_heights_m=','.join(str(r['height_m']) if r['height_m'] is not None
                                           else 'missing' for r in report['reported']),
               earliest_unresolved_m=unknown.get('height_m'),earliest_unresolved_reason=unknown.get('reason'),
               probe_status=probe.get('status'),probe_reason=probe.get('reason'),
               probe_witness_m=witness.get('height_m'),probe_lapse_c_per_km=witness.get('lapse_c_per_km'))
    return row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path,help='single-station IGRA v2 fixed-width text or ZIP')
    parser.add_argument('--date',type=date.fromisoformat,help='select nominal UTC date (YYYY-MM-DD)')
    parser.add_argument('--hour',type=int,choices=[*range(24),99],metavar='H',help='select nominal UTC hour (99 = unknown)')
    parser.add_argument('--step',type=int,default=200,help='candidate spacing from 5000 m (default 200 m)')
    parser.add_argument('--max-gap',type=int,default=1000,help='largest interpolation span (default 1000 m)')
    parser.add_argument('--at',type=int,metavar='M',help='add independent audit of candidate height, in metres')
    parser.add_argument('--include-knots',action='store_true',help='test all native measured heights alongside the regular grid')
    parser.add_argument('--trace',action='store_true',help='include each tested candidate in JSONL')
    parser.add_argument('--levels',action='store_true',help='include every input level and processing flag in JSONL')
    parser.add_argument('--format',choices=('tsv','jsonl'),default='tsv')
    parser.add_argument('--output',type=Path,help='save atomically after complete read (default stdout)')
    args = parser.parse_args(argv)
    if not 1 <= args.step <= CEILING-FLOOR or args.max_gap < 1:
        parser.error('step must be 1..17000 m and max-gap must be positive')
    if args.at is not None and not FLOOR <= args.at <= CEILING:
        parser.error('--at must lie in the 5000..22000 m search interval')
    if (args.trace or args.levels) and args.format != 'jsonl':
        parser.error('--trace and --levels need --format jsonl')
    try:
        if args.output and args.output.exists() and args.input.samefile(args.output):
            parser.error('input and output must be distinct files')
        with open_station(args.input) as stream, destination(args.output) as output:
            columns = COLUMNS + (['candidate_basis'] if args.include_knots else [])
            writer = csv.DictWriter(output,fieldnames=columns,delimiter='\t',lineterminator='\n')
            if args.format == 'tsv':
                writer.writeheader()
            matched = 0
            for header, levels in soundings(stream):
                if args.date and header['date_utc'] != args.date.isoformat():
                    continue
                hour = header['nominal_hour_utc']
                if args.hour is not None and args.hour != (99 if hour is None else hour):
                    continue
                report = analyze(header,levels,args.step,args.max_gap,args.at,args.trace,args.include_knots)
                if args.levels:
                    report['levels'] = [row.record() for row in levels]
                if args.format == 'jsonl':
                    print(json.dumps(report,ensure_ascii=False,separators=(',',':')),file=output)
                else:
                    row = small_row(report)
                    if args.include_knots:
                        row['candidate_basis'] = report['candidate_basis']
                    writer.writerow(row)
                matched += 1
            if not matched:
                raise ValueError('no soundings match the requested date/hour')
    except (ValueError,OSError,zipfile.BadZipFile,RuntimeError) as exc:
        parser.exit(2,f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()
