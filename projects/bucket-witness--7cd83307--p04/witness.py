#!/usr/bin/env python3
"""Bucket Witness | Inspect two-choice placements and reproduce paired load curves."""
import argparse
import json
from pathlib import Path
import sys

from comparison import run_comparison
from model import inspect, instance
from study import graph, run


def nonnegative(raw):
    value = int(raw)
    if value < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return value


def positive(raw):
    value = int(raw)
    if value <= 0:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return value


def numbers(raw):
    values = [nonnegative(n) for n in raw.split(",")]
    if len(values) != len(set(values)):
        raise argparse.ArgumentTypeError("expected distinct comma-separated integers")
    return sorted(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("inspect", help="diagnose one ordered graph and print JSON certificates")
    show.add_argument("input", help="JSON file, or - for stdin")
    show.add_argument("--budget", type=nonnegative, default=2, help="maximum evictions per key")
    show.add_argument("--seed", type=int, default=1, help="walk seed, distinct from graph seed")
    gen = sub.add_parser("generate", help="regenerate a seeded row's exact ordered graph")
    gen.add_argument("--width", type=positive, required=True)
    gen.add_argument("--keys", type=nonnegative, required=True)
    gen.add_argument("--graph-seed", type=int, required=True)
    sweep = sub.add_parser("sweep", help="write raw trials, summaries and paired contrasts")
    sweep.add_argument("--out", type=Path, required=True)
    sweep.add_argument("--width", type=positive, default=64)
    sweep.add_argument("--keys", type=numbers, default=[48, 60, 64, 72, 80])
    sweep.add_argument("--budgets", type=numbers, default=[0, 2, 8, 32])
    sweep.add_argument("--trials", type=positive, default=128)
    sweep.add_argument("--seed", type=int, default=47017)
    compare = sub.add_parser("compare", help="reproduce bounded BFS and arrival-order comparisons")
    compare.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
            width, pairs = instance(json.loads(raw))
            result = inspect(width, pairs, args.seed, args.budget)
        elif args.command == "generate":
            pairs = graph(args.graph_seed, args.width, args.keys)
            result = {"width": args.width, "pairs": [[a, b - args.width] for a, b in pairs]}
        elif args.command == "compare":
            result = run_comparison(args.out)
        else:
            result = run(args.out, args.width, args.keys, args.budgets, args.trials, args.seed)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f"bucket-witness: {error}\n")


if __name__ == "__main__":
    main()
