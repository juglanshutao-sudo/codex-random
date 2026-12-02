#!/usr/bin/env python3
"""Replay binary observations or measure finite-horizon coverage."""
import argparse
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ledger import evaluate, replay, schedule, write_rows


def probability(v):
    p = float(v)
    if not 0 <= p <= 1:
        raise argparse.ArgumentTypeError("must be a probability in [0,1]")
    return p


def confidence_to_alpha(v):
    try:
        level = Decimal(v)
        if not level.is_finite() or not Decimal(".5") <= level <= Decimal(".999999999"):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError("confidence must be in [.5,.999999999]") from None
    return float(1-level)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    path = subs.add_parser("replay", help="intervals and first exclusion on one path")
    inp = path.add_mutually_exclusive_group(required=True)
    inp.add_argument("--bits", help="0/1 observations, whitespace allowed")
    inp.add_argument("--file", type=Path, help="text file containing binary observations")
    path.add_argument("--benchmark", type=probability, default=.5)
    risk = subs.add_parser("risk", help="compute null risk and mean final widths")
    risk.add_argument("--p", type=probability, default=.5, help="iid truth and tested benchmark")
    risk.add_argument("--horizon", type=int, default=100)
    risk.add_argument("--detail", action="store_true", help="emit mass at each look")
    for sub in (path,risk):
        sub.add_argument("--first", type=int, default=10, help="first look (default 10)")
        sub.add_argument("--every", type=int, default=1, help="spacing in draws (final draw always included)")
        sub.add_argument("--confidence", type=confidence_to_alpha, default=.05,
                         metavar="LEVEL", help="coverage level (default .95)")
    args = parser.parse_args(argv)
    try:
        if args.mode == "replay":
            raw = args.file.read_text(encoding="utf-8") if args.file else args.bits
            bits = "".join(raw.split())
            if not bits or set(bits) - {"0","1"}:
                raise ValueError("expected a nonempty 0/1 path")
            looks = schedule(len(bits), args.first, args.every)
            rows = replay(bits, args.benchmark, args.confidence, looks)
        else:
            looks = schedule(args.horizon,args.first,args.every)
            result, detail = evaluate(args.p, args.confidence, looks)
            rows = detail if args.detail else [result]
        write_rows(sys.stdout, rows)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
