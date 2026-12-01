"""Reproduce the Stockout Lens study or audit a table of daily sales and caps."""
import argparse
import csv
from collections import Counter
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import statistics
import sys
from tempfile import NamedTemporaryFile

from model import fit, loss, nearest_rank, read_rows

DEMAND = [1]*10 + [3]*20 + [5]*28 + [8]*26 + [13]*16
CAPS = [2]*4 + [5]*2 + [9]*2 + [14]*2
REGIMES = ('open', 'mixed', 'closed', 'informative')


def stream(seed, label):
    return random.Random(f"stockout-lens-v1/{seed}/{label}")


def generate(seed, n, test_n, regime):
    train_rng, cap_rng, test_rng = (stream(seed, s) for s in ('demand', 'cap', 'test'))
    rows = []
    for _ in range(n):
        demand = train_rng.choice(DEMAND)
        if regime == 'open':
            cap = 14
        elif regime == 'mixed':
            cap = cap_rng.choice(CAPS)
        elif regime == 'closed':
            cap = 5
        elif regime == 'informative':
            cap = 1 if demand <= 5 else 14
        else:
            raise ValueError("unknown inventory regime")
        rows.append((min(demand, cap), cap))
    return rows, Counter(test_rng.choice(DEMAND) for _ in range(test_n))


def evaluate(seed, n, test_n, regime, short, over):
    level = Fraction(short, short + over)
    rows, holdout = generate(seed, n, test_n, regime)
    result = fit(rows, level)
    naive, km = result['naive'], result['km']
    policy = naive if km is None else km
    oracle = nearest_rank(DEMAND, level)

    def total_cost(q):
        return sum(count * loss(q, d, short, over) for d,count in holdout.items())

    cost_naive, cost_policy, cost_oracle = map(total_cost, [naive, policy, oracle])
    return dict(regime=regime, seed=seed, train_n=n, test_n=test_n,
                short=short, over=over, sold_out=result['sold_out'],
                final_cdf=result['final_cdf'], naive_q=naive, km_q=km, policy_q=policy,
                oracle_q=oracle, naive_total=cost_naive, policy_total=cost_policy,
                oracle_total=cost_oracle, paired_total=cost_policy-cost_naive,
                oracle_gap_total=cost_policy-cost_oracle)


def summarize(rows):
    deltas = [r['paired_total'] / r['test_n'] for r in rows]
    per_day = lambda name: statistics.mean(r[name] / r['test_n'] for r in rows)
    return dict(
        regime=rows[0]['regime'], train_n=rows[0]['train_n'], seeds=len(rows),
        unreached=sum(r['km_q'] is None for r in rows),
        wins=sum(x < 0 for x in deltas), ties=deltas.count(0), losses=sum(x > 0 for x in deltas),
        naive_cost=round(per_day('naive_total'), 6),
        policy_cost=round(per_day('policy_total'), 6),
        oracle_cost=round(per_day('oracle_total'), 6),
        mean_delta=round(statistics.mean(deltas), 6),
        mc_se=round(statistics.stdev(deltas) / math.sqrt(len(deltas)), 6) if len(rows)>1 else None)


def positive(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def write_csv(path, rows):
    # Replace a complete table atomically, keeping header and body together.
    with NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=path.parent,
                            delete=False) as f:
        temp = Path(f.name)
        try:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='cmd', required=True)
    audit = commands.add_parser('fit', help='fit daily CSV (sales,cap) and print exact risk table')
    audit.add_argument('file', type=Path)
    run = commands.add_parser('study', help='replay paired held-out losses')
    run.add_argument('--out', type=Path, required=True, help='directory for trials.csv and summary.csv')
    run.add_argument('--seed-start', type=int, default=0)
    run.add_argument('--seeds', type=positive, default=32)
    run.add_argument('--train', type=positive, nargs='+', default=[32,192])
    run.add_argument('--test', type=positive, default=2048)
    run.add_argument('--regimes', choices=REGIMES, nargs='+', default=list(REGIMES))
    for sub in (audit, run):
        sub.add_argument('--short', type=positive, default=4)
        sub.add_argument('--over', type=positive, default=1)
    args = p.parse_args(argv)
    if args.cmd == 'fit':
        result = fit(read_rows(args.file), Fraction(args.short, args.short + args.over))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    trials, summaries = [], []
    for regime in dict.fromkeys(args.regimes):
        for n in dict.fromkeys(args.train):
            rows = [evaluate(seed, n, args.test, regime, args.short, args.over)
                    for seed in range(args.seed_start,args.seed_start+args.seeds)]
            summaries.append(summarize(rows))
            trials.extend(rows)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / 'trials.csv', trials)
    write_csv(args.out / 'summary.csv', summaries)
    print(f"{len(trials)} trials, {len(summaries)} comparisons in {args.out}")


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, csv.Error) as exc:
        sys.exit(f"stockout: {exc}")
