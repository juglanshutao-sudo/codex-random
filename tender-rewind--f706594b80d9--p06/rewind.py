#!/usr/bin/env python3
"""Tender Rewind · offline, as-of reconstruction of OCDS 1.1 procurements."""
import argparse
import csv
import sys

from comparison import compare
from core import as_of, replay
from jsonio import encode
from report import markdown


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command', required=True)
    for name, description in [('snapshot', 'compile one process as of an inclusive instant'),
                              ('history', 'export field changes with their source releases'),
                              ('diff', 'compare two inclusive cutoffs with per-change release evidence')]:
        p = commands.add_parser(name, help=description)
        p.add_argument('packages', nargs='+', help='local release package JSON files')
        p.add_argument('--ocid', required=True, help='exact contracting process identifier')
        if name == 'diff':
            p.add_argument('--from', dest='start', required=True, help='earlier inclusive UTC date or RFC 3339 time')
            p.add_argument('--to', dest='end', required=True, help='later inclusive UTC date or RFC 3339 time')
            p.add_argument('--format', choices=['json', 'markdown'], default='json')
            p.add_argument('--path', help='limit the comparison to one stable path')
        else:
            p.add_argument('--as-of', metavar='TIME', help='inclusive RFC 3339 time, or YYYY-MM-DD through the end of the UTC day')
        p.add_argument('--ties', choices=['reject', 'id'], default='reject',
                       help='resolve conflicting writes at one instant (id = lexicographic release-ID order)')
        if name == 'history':
            p.add_argument('--path', help='include this stable path and its descendants')
            p.add_argument('--format', choices=['csv', 'jsonl'], default='csv')
    args = cli.parse_args()
    if getattr(args, 'path', None) and not args.path.startswith('/'):
        cli.error('--path must begin with /')
    try:
        if args.command == 'diff':
            report = compare(args.packages, args.ocid, args.start, args.end, args.path or '', args.ties)
            print(markdown(report) if args.format == 'markdown' else encode(report, pretty=True))
            return
        cutoff = as_of(args.as_of) if args.as_of else None
        snapshot, events, notes = replay(args.packages, args.ocid, cutoff, args.ties, args.command == 'history')
        for note in notes:
            print('note:', note, file=sys.stderr)
        if args.command == 'snapshot':
            print(encode(snapshot, pretty=True))
            return
        fields = ['date','release_id','tag','path','operation','before','after','source','package_uri']
        if args.format == 'csv':
            writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
        prefix = (args.path or '').rstrip('/')
        for event in events:
            if prefix and event['path'] != prefix and not event['path'].startswith(prefix + '/'):
                continue
            if args.format == 'jsonl':
                print(encode(event))
            else:
                writer.writerow({k: encode(v) if k in ('before','after','tag') else v for k,v in event.items()})
    except BrokenPipeError:
        return
    except (ValueError, OSError, OverflowError) as exc:
        cli.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
