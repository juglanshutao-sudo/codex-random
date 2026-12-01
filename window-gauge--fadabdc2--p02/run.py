#!/usr/bin/env python3
"""Window Gauge command line."""
import argparse
from pathlib import Path
from tempfile import TemporaryFile
import shutil
import sys

from study import BUDGETS, PERCENTS, experiment, replay


def integers(text):
    try:
        items = [int(x) for x in text.split(',')]
    except ValueError:
        raise argparse.ArgumentTypeError('use comma-separated positive integers') from None
    if min(items) < 1:
        raise argparse.ArgumentTypeError('all values must be positive')
    return items


def main():
    parser = argparse.ArgumentParser(description='Measure rank error over variable-width stream windows.')
    commands = parser.add_subparsers(dest='command', required=True)
    study = commands.add_parser('study', help='run the preregistered experiment')
    study.add_argument('--out', type=Path, required=True, help='directory for study results')
    study.add_argument('--seeds', type=int, default=24, help='number of seed replicates')
    study.add_argument('--seed-start', type=int, default=0)
    study.add_argument('--budgets', type=integers, default=list(BUDGETS))
    study.add_argument('--trace', action='store_true', help='also save every query and quantile')
    player = commands.add_parser('replay', help='write query-level CSV for a stream')
    player.add_argument('input', type=Path, help='CSV with a single value column')
    player.add_argument('--widths', type=integers, required=True, help='cycle of lookback widths')
    player.add_argument('--every', type=int, default=1, help='query stride after largest width is available')
    player.add_argument('--budget', type=int, default=8, help='representative slots per pane')
    player.add_argument('--pane', type=int, default=128)
    player.add_argument('--seed', type=int, default=0)
    player.add_argument('--percentiles', type=integers, default=list(PERCENTS))
    args = parser.parse_args()
    try:
        if args.command == 'study':
            if args.seeds < 1 or len(set(args.budgets)) != len(args.budgets) or any(128 % b for b in args.budgets):
                raise ValueError('seeds must be positive; budgets must be distinct divisors of 128')
            seeds = list(range(args.seed_start, args.seed_start + args.seeds))
            if args.out.exists() and any(args.out.iterdir()):
                raise ValueError('choose a new or empty output directory')
            summary = experiment(args.out, seeds, args.budgets, args.trace)
            print(f'{len(seeds)} seeds, {len(args.budgets)} budgets, {summary["missing"]} missing estimates')
            primary = summary.get('primary')
            if primary:
                label = 'Registered seeds' if primary['registered_sample'] else 'Exploratory seeds'
                print(f'{label}: primary error ratio {primary["ratio"]:.5f}')
                if primary['interval_95']:
                    print(f'95% paired interval {primary["interval_95"]}')
        else:
            if args.every < 1 or max(args.percentiles) > 100:
                raise ValueError('every must be positive and percentiles within 1..100')
            with args.input.open(newline='') as src, TemporaryFile(mode='w+', newline='') as spool:
                replay(src, spool, args.seed, args.budget, args.widths, args.every, args.pane, args.percentiles)
                spool.seek(0)
                shutil.copyfileobj(spool, sys.stdout)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'window-gauge: {exc}\n')


if __name__ == '__main__':
    main()
