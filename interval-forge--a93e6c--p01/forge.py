#!/usr/bin/env python3
"""Join two half-open interval tables and measure candidate visits."""
import argparse
import csv
import json
from pathlib import Path
import sys

from experiments import compare, run_study, workload
from joins import Metrics, PLANS, Pair, Row, read_rows


def print_json(value, file=sys.stdout):
    print(json.dumps(value, ensure_ascii=False, indent=2), file=file)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    join = sub.add_parser("join", help="write every overlap as CSV; metrics go to stderr")
    join.add_argument("--plan", choices=PLANS, default="sweep")
    for cmd in (join, sub.add_parser("compare", help="verify all plans against an exhaustive oracle")):
        cmd.add_argument("left", type=Path)
        cmd.add_argument("right", type=Path)
    sub.add_parser("study", help="run the twelve preregistered trials and emit JSON")
    sub.add_parser("benchmark", help="time three physical plans in balanced paired blocks")
    gen = sub.add_parser("generate", help="emit one side of a deterministic paired scenario")
    gen.add_argument("kind", choices=("sparse", "dense", "tails", "clusters"))
    gen.add_argument("side", choices=("left", "right"))
    gen.add_argument("--size", type=int, default=256)
    gen.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.command == "study":
        print_json(run_study())
    elif args.command == "benchmark":
        from timing import benchmark
        print_json(benchmark())
    elif args.command == "generate":
        if args.size < 0:
            parser.error("size must be nonnegative")
        tables = workload(args.kind, args.size, args.seed)
        writer.writerow(Row._fields)
        writer.writerows(tables[0 if args.side == "left" else 1])
    else:
        left, right = read_rows(args.left), read_rows(args.right)
        if args.command == "compare":
            print_json(compare(left, right))
        else:
            metrics = Metrics()
            writer.writerow(Pair._fields)
            writer.writerows(PLANS[args.plan](left, right, metrics))
            print_json({"plan": args.plan, **metrics.report(args.plan)}, file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"forge: {error}")
