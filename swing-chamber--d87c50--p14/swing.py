"""Command line entry point for Swing Chamber."""
import argparse
import csv
import json
from pathlib import Path
import sys

from chamber import analyze, validate


def load(path):
    raw = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')
    game = json.loads(raw)
    if not isinstance(game, dict) or 'quota' not in game or not isinstance(game.get('members'), list):
        raise ValueError("expected a JSON object with quota and a members array")
    members = []
    for item in game['members']:
        if not isinstance(item, dict) or 'name' not in item or 'weight' not in item:
            raise ValueError("each member needs a name and a weight")
        members.append((item['name'], item['weight']))
    title = game.get('name', 'Weighted assembly')
    if not isinstance(title, str) or not title.strip() or not title.isprintable():
        raise ValueError("assembly name must be a printable, nonblank string")
    validate(members, game['quota'])
    return title, members, game['quota']


def show(report):
    print(f"{report['assembly']} | {report['quota']} votes to pass, {report['total_weight']} available")
    print()
    headings = ['Member', 'Weight', 'Seat share', 'Swings', 'Banzhaf share', 'Pivotal orders', 'Shapley–Shubik', 'Role']
    table = [headings]
    for r in report['members']:
        role = 'dummy' if r['dummy'] else 'veto' if r['veto'] else '—'
        table.append([r['name'], str(r['weight']), r['seat_share'], str(r['swings']), r['banzhaf'],
                      str(r['pivotal_orders']), r['shapley_shubik'], role])
    widths = [max(len(s) for s in col) for col in zip(*table)]
    for row in table:
        print('  '.join(s.ljust(w) for s, w in zip(row, widths)).rstrip())
    print(f"\nEach Banzhaf share divides a member's swings by {report['total_swings']} swings across all members.")
    print(f"Each Shapley–Shubik share divides their pivotal orders by {report['orderings']} equally weighted roll calls.")
    print("\nWhen does one member change the outcome?")
    for r in report['members']:
        w = r['witness']
        if w is None:
            print(f"  {r['name']} has no losing coalition that its votes can turn into a winner.")
            continue
        before = ', '.join(w['losing']) or 'empty coalition'
        after = ', '.join(w['winning'])
        print(f"  Add {r['name']} to [{before}] ({w['before_weight']} votes, loses) → "
              f"[{after}] ({w['after_weight']} votes, wins).")
    if any(r['veto'] for r in report['members']):
        print("\nA veto member must belong to every winning coalition.")


def sweep_rows(members, first, last):
    for q in range(first, last + 1):
        for row in analyze(members, q)['members']:
            yield (q, row['name'], row['weight'], row['swings'], row['banzhaf'],
                   row['absolute_banzhaf'], row['pivotal_orders'], row['shapley_shubik'])


def main():
    parser = argparse.ArgumentParser(description='Explain pivotal voting power in a weighted yes/no assembly.')
    subs = parser.add_subparsers(dest='mode', required=True)
    report = subs.add_parser('report', help='compare power with seat share and show decisive coalitions')
    report.add_argument('--json', action='store_true', help='include exact counts by coalition size and witnesses')
    report.add_argument('--quota', type=int, help='try a different passing threshold')
    sweep = subs.add_parser('sweep', help='write a CSV row per quota and member')
    sweep.add_argument('--first', type=int, default=1, help='lowest quota, inclusive (default 1)')
    sweep.add_argument('--last', type=int, help='highest quota, inclusive (default total weight)')
    for sub in (report, sweep):
        sub.add_argument('assembly', help='assembly JSON file, or - to read standard input')
    args = parser.parse_args()
    try:
        name, members, q = load(args.assembly)
        if args.mode == 'report':
            result = analyze(members, q if args.quota is None else args.quota)
            result['assembly'] = name
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                show(result)
        else:
            total = sum(w for _, w in members)
            last = total if args.last is None else args.last
            if not 1 <= args.first <= last <= total:
                raise ValueError(f'sweep requires 1 <= first <= last <= {total}')
            if last - args.first >= 1000:
                raise ValueError('request at most 1000 consecutive quotas using --first and --last')
            rows = list(sweep_rows(members, args.first, last))
            out = csv.writer(sys.stdout, lineterminator='\n')
            out.writerow(('quota','member','weight','swings','banzhaf','absolute_banzhaf','pivotal_orders','shapley_shubik'))
            out.writerows(rows)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'swing: {exc}\n')


if __name__ == '__main__':
    main()
