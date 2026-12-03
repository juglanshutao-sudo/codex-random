"""Summarize batch-size interactions and age effects from saved study rows."""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import fmean

from lab import bootstrap, csv_out


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def estimate(values):
    low, high = bootstrap(values)
    return dict(seeds=len(values), mean=fmean(values), low95=low, high95=high)


def compare(rows, small, large):
    table = defaultdict(dict)
    for row in rows:
        p = Decimal(row['period']) if row['policy'] == 'stale' else None
        key = (int(row['batch']), row['policy'], p)
        seed = int(row['seed'])
        if seed in table[key]:
            raise ValueError(f'duplicate replicate {key}, seed {seed}')
        table[key][seed] = float(row['mean_wait'])
    seeds = sorted(table[small, 'fresh', None])
    if len(seeds) < 2 or set(seeds) != table[large, 'fresh', None].keys():
        raise ValueError('need the same two or more seeds for both batch sizes')
    periods = sorted(p for b, policy, p in table if b == small and policy == 'stale')
    if set(periods) != {p for b, policy, p in table if b == large and policy == 'stale'}:
        raise ValueError('batch sizes must cover the same periods')
    fresh = [table[large, 'fresh', None][s] - table[small, 'fresh', None][s] for s in seeds]
    summary = [dict(metric='fresh_wait_difference', period='', small=small, large=large, **estimate(fresh))]
    for p in periods:
        if any(table[b, 'stale', p].keys() != set(seeds) for b in (small, large)):
            raise ValueError(f'unpaired seed at period {p}')
        diffs = [(table[large, 'stale', p][s] - table[large, 'fresh', None][s])
                 - (table[small, 'stale', p][s] - table[small, 'fresh', None][s])
                 for s in seeds]
        summary.append(dict(metric='difference_in_staleness_penalty', period=p, small=small,
                            large=large, **estimate(diffs)))
    return summary


def age_effect(rows):
    groups = defaultdict(dict)
    for row in rows:
        size = int(row['measured'])
        if not size:
            continue
        key = (int(row['batch']), Decimal(row['period']), int(row['quarter']))
        seed = int(row['seed'])
        if seed in groups[key]:
            raise ValueError(f'duplicate age bucket {key}, seed {seed}')
        groups[key][seed] = (int(row['longer_queue']) / size,
                             int(row['longer_queue_shorter_wait']) / size,
                             float(row['excess_wait_sum']) / size)
    summary = []
    paired = []
    for (batch, period, quarter), values in sorted(groups.items()):
        wrong, paradox, excess = zip(*values.values())
        summary.append(dict(batch=batch, period=period, quarter=quarter, nonempty_seeds=len(wrong),
                            longer_rate=fmean(wrong), longer_shorter_wait_rate=fmean(paradox),
                            mean_local_excess=fmean(excess)))
        if quarter == 1:
            last = groups.get((batch, period, 4), {})
            matched = sorted(values.keys() & last.keys())
            if len(matched) >= 2:
                change = [last[s][0] - values[s][0] for s in matched]
                paired.append(dict(batch=batch, period=period, **estimate(change)))
    return summary, paired


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path, help='directory produced by lab.py study')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--small', default=1, type=int)
    parser.add_argument('--large', default=8, type=int)
    args = parser.parse_args()
    try:
        if args.small >= args.large:
            raise ValueError('require --small < --large')
        contrasts = compare(read(args.study / 'replicates.csv'), args.small, args.large)
        summary, changes = age_effect(read(args.study / 'phase.csv'))
        args.out.mkdir(parents=True, exist_ok=True)
        csv_out(args.out / 'interaction.csv', contrasts)
        csv_out(args.out / 'age.csv', summary, ['batch', 'period', 'quarter', 'nonempty_seeds',
                                                  'longer_rate', 'longer_shorter_wait_rate', 'mean_local_excess'])
        csv_out(args.out / 'late-minus-early.csv', changes, ['batch', 'period', 'seeds', 'mean', 'low95', 'high95'])
        for row in contrasts:
            print(f"{row['metric']:31} T={str(row['period']):>5}  {row['mean']:+.6f}"
                  f" [{row['low95']:+.6f}, {row['high95']:+.6f}]")
    except (ValueError, OSError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
