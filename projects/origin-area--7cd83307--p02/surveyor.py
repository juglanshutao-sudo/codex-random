"""CLI for inspecting a single polygon or reproducing paired offset sweeps."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

from area import inspect_ring
from experiment import EXPONENTS, run_survey


def load_ring(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        if next(reader, None) != ["x", "y"]:
            raise ValueError("expected CSV header x,y")
        ring = []
        for coords in reader:
            if len(coords) != 2:
                raise ValueError(f"line {reader.line_num}: expected two coordinates")
            try:
                ring.append(tuple(Q(axis.strip()) for axis in coords))
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"line {reader.line_num}: expected finite decimals or fractions") from exc
    if len(ring)>1 and ring[-1] == ring[0]:
        ring.pop()
    return ring


def main():
    parser = argparse.ArgumentParser(description="Measure how coordinate storage and arithmetic change signed polygon area.")
    sub = parser.add_subparsers(dest="command", required=True)
    detect = sub.add_parser("inspect", help="read exact coordinates from an x,y CSV")
    detect.add_argument("polygon", type=Path)
    sweep = sub.add_parser("sweep", help="run a paired, deterministic study and save four CSV tables")
    sweep.add_argument("--out", required=True, type=Path)
    sweep.add_argument("--seeds", type=int, default=8, metavar="N", help="use seed IDs 0 through N-1 (default 8)")
    sweep.add_argument("--exponents", type=int, nargs="+", default=EXPONENTS, metavar="P",
                       help="test 2^P offsets, additionally including offset zero (range 0..100)")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            print(json.dumps(list(inspect_ring(load_ring(args.polygon))), default=str, indent=2))
        else:
            if args.seeds<1 or any(p<0 or p>100 for p in args.exponents):
                raise ValueError("seed count must be positive; exponents must lie in 0..100")
            count, comparisons = run_survey(args.out, range(args.seeds), sorted(set(args.exponents)))
            print(f"Wrote {count} measurements to {args.out}.")
            for r in comparisons:
                print(f"{r['hypothesis']} {r['verdict']} ({r['pairs']} pairs, "
                      f"{r['baseline_failures']} → {r['treatment_failures']} failures)")
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"surveyor: {exc}\n")

if __name__ == "__main__":
    main()
