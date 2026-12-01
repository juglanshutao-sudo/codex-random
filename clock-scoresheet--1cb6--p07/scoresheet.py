#!/usr/bin/env python3
"""Reconstruct elapsed time from annotated PGN mainline clocks."""
import argparse
import csv
import json
import re
import sys
from contextlib import nullcontext

from clock_model import reconstruct, seconds
from pgn_reader import PgnError, US, read_games


def parse_seconds(raw):
    if not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,6})?', raw):
        raise argparse.ArgumentTypeError('use nonnegative decimal seconds, up to six decimal places')
    whole, _, frac = raw.partition('.')
    return int(whole) * US + int(frac.ljust(6, '0'))


def table(report):
    headers = report['headers']
    c = report['control']
    print(f"Game {report['game']} · {headers.get('White', '?')} — {headers.get('Black', '?')} · {headers.get('Event', '?')}")
    print(f"TimeControl {c['raw'] or '?'} | {c['kind']} | opening {c['opening']} | seconds")
    print("  MOVE  SAN       CLOCK      EMT  ELAPSED  BASIS     CLOCK EVIDENCE")
    for row in report['rows']:
        label = str(row['move']) + ('.' if row['side'] == 'white' else '...')
        note = row['reason']
        if row['interval'] is not None:
            note += f" #{row['interval']}"
        if row['issues']:
            note += ' · ' + ', '.join(row['issues'])
        print(f"{label:>6}  {row['san']:<6} {row['clock_s'] or '·':>8} {row['emt_s'] or '·':>8} "
              f"{row['elapsed_s'] or '·':>8}  {row['basis']:<8}  {note}")
    for span in report['intervals']:
        if span['status'] != 'single':
            plies = ','.join(map(str, span['plies']))
            print(f"  #{span['id']} {span['side']} plies [{plies}]: {span['before_s']} + "
                  f"{len(span['plies'])} × {span['increment_s']} − {span['after_s']} = "
                  f"{span['delta_s']} s ({span['status']})")
            check = span.get('emt_check', {})
            if check.get('reported_plies'):
                print(f"     EMT {check['reported_s']} s; remaining {check['residual_s']} s for "
                      f"plies {check['unreported_plies']} ({check['status']})")
    counts = report['coverage']
    print(f"Coverage: {counts.get('clock', 0)} clock / {counts.get('emt', 0)} reported / "
          f"{counts.get('interval_residual', 0)} interval residual / {counts.get('unknown', 0)} unresolved · {len(report['issues'])} issues")
    print()


COLUMNS = ['game', 'ply', 'move', 'side', 'san', 'clock_s', 'emt_s', 'elapsed_s', 'basis',
           'reason', 'interval', 'anchor_ply', 'interval_plies', 'interval_delta_s', 'interval_emt_check', 'interval_residual_s', 'issues']


def csv_rows(writer, report):
    for row in report['rows']:
        fields = {k: row[k] for k in COLUMNS if k in row}
        fields.update(game=report['game'], issues='|'.join(row['issues']))
        if row['interval']:
            span = report['intervals'][row['interval'] - 1]
            check = span.get('emt_check', {})
            fields.update(interval_emt_check=check.get('status'), interval_residual_s=check.get('residual_s'))
            fields.update(anchor_ply=span['anchor_ply'], interval_plies=' '.join(map(str, span['plies'])),
                          interval_delta_s=span['delta_s'])
        writer.writerow(fields)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pgn', nargs='?', default='-', help='UTF-8 PGN path, or - for stdin')
    parser.add_argument('-f', '--format', choices=['table', 'json', 'jsonl', 'csv'], default='table')
    parser.add_argument('--game', type=int, help='only emit this game, numbered from 1')
    parser.add_argument('--opening', choices=['auto', 'base', 'observed'], default='auto',
                        help='assume declared base clock, or start with first observed clock per side')
    parser.add_argument('--tolerance', default=0, type=parse_seconds, metavar='SECONDS',
                        help='allowed discrepancy between clock and explicit EMT (default 0)')
    parser.add_argument('--resolve-residual', action='store_true',
                        help='infer a sole unreported elapsed time from a consistent multi-move interval')
    parser.add_argument('--strict', action='store_true', help='exit 1 after reporting integrity issues or unknown clock rules')
    args = parser.parse_args(argv)
    if args.game is not None and args.game < 1:
        parser.error('--game must be positive')
    writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS, lineterminator='\n') if args.format == 'csv' else None
    collected = []
    issue = False
    seen = 0
    try:
        stream = nullcontext(sys.stdin) if args.pgn == '-' else open(args.pgn, encoding='utf-8-sig')
        with stream as source:
            for index, game in enumerate(read_games(source), 1):
                if args.game is not None and args.game != index:
                    continue
                report = reconstruct(game, args.opening, args.tolerance, args.resolve_residual)
                report.update(game=index)
                issue |= bool(report['issues']) or report['control']['increment_s'] is None
                seen += 1
                if args.format == 'jsonl':
                    print(json.dumps(report, ensure_ascii=False, separators=(',', ':')))
                elif args.format == 'json':
                    collected.append(report)
                elif writer:
                    if seen == 1:
                        writer.writeheader()
                    csv_rows(writer, report)
                else:
                    table(report)
                if args.game is not None:
                    break
        if not seen:
            raise PgnError('no matching game in input' if args.game else 'empty PGN input')
        if args.format == 'json':
            print(json.dumps(dict(schema=1, unit='seconds', tolerance_s=seconds(args.tolerance), games=collected),
                             ensure_ascii=False, indent=2))
    except (PgnError, OSError, UnicodeError) as error:
        print(f'scoresheet: {error}', file=sys.stderr)
        return 2
    return int(args.strict and issue)


if __name__ == '__main__':
    sys.exit(main())
