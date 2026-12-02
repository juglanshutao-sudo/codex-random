"""CLI for inspecting a single polygon or reproducing paired offset sweeps."""
import argparse
import csv
from fractions import Fraction as Q
from decimal import Decimal, InvalidOperation
import re
import json
from pathlib import Path
import sys

from area import inspect_ring
from anchors import anchor_rows
from experiment import EXPONENTS, run_survey


def exact_number(token):
    """Read bounded decimal and integer-fraction tokens without binary or context rounding."""
    if len(token) > 10002:
        raise ValueError("coordinate exceeds the 10000-digit input bound")
    if "/" in token:
        parts = token.split("/")
        if len(parts) != 2 or not all(re.fullmatch(r"[+-]?[0-9]+", value) for value in parts):
            raise ValueError("expected an integer fraction")
        return Q(int(Decimal(parts[0])), int(Decimal(parts[1])))
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[eE][+-]?[0-9]+)?", token):
        raise ValueError("expected a finite decimal")
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise ValueError("invalid exponent") from exc
    if value.adjusted() >= 10000 or value.as_tuple().exponent < -10000:
        raise ValueError("coordinate exceeds the 10000-digit input bound")
    return Q(value)


def rational_text(value):
    # Decimal(int) constructs exact digits independently of Python's int-to-str limit.
    numerator = str(Decimal(value.numerator))
    if value.denominator == 1:
        return numerator
    return numerator + "/" + str(Decimal(value.denominator))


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
                ring.append(tuple(exact_number(axis.strip()) for axis in coords))
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from exc
    if len(ring)>1 and ring[-1] == ring[0]:
        ring.pop()
    return ring


def main():
    parser = argparse.ArgumentParser(description="Measure how coordinate storage and arithmetic change signed polygon area.")
    sub = parser.add_subparsers(dest="command", required=True)
    detect = sub.add_parser("inspect", help="read exact coordinates from an x,y CSV")
    detect.add_argument("polygon", type=Path)
    origins = sub.add_parser("anchors", help="compare all cyclic starts of a single ring")
    origins.add_argument("polygon", type=Path)
    sweep = sub.add_parser("sweep", help="run a paired, deterministic study and save four CSV tables")
    sweep.add_argument("--out", required=True, type=Path)
    sweep.add_argument("--seeds", type=int, default=8, metavar="N", help="use seed IDs 0 through N-1 (default 8)")
    sweep.add_argument("--exponents", type=int, nargs="+", default=EXPONENTS, metavar="P",
                       help="test 2^P offsets, additionally including offset zero (range 0..100)")
    args = parser.parse_args()
    try:
        if args.command in {"inspect", "anchors"}:
            evaluate = inspect_ring if args.command == "inspect" else anchor_rows
            print(json.dumps(list(evaluate(load_ring(args.polygon))), default=rational_text, indent=2))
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
