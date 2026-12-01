"""Command line interface for Clock Sieve. All output may be redirected."""
import argparse
import csv
import json
import sys

from model import SCENARIOS, trace, twins
from sieve import estimate

FIELDS = ["send_ns", "recv_ns"]


def read_pairs(stream):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError("CSV header must be send_ns,recv_ns")
    pairs = []
    for row in reader:
        try:
            if None in row:
                raise ValueError("unexpected column")
            pairs.append(tuple(int(row[k]) for k in FIELDS))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"invalid integer nanosecond pair at CSV line {reader.line_num}") from exc
    return pairs


def main():
    parser = argparse.ArgumentParser(description="Estimate receiver clock skew from one-way timestamp pairs")
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("simulate", help="write synthetic matched timestamp CSV to stdout")
    sim.add_argument("--scenario", choices=SCENARIOS, default="rising")
    sim.add_argument("--seed", type=int, default=1000)
    sim.add_argument("--ppm", type=int, default=40)
    sim.add_argument("--span", type=int, default=600, help="span in seconds")
    sim.add_argument("--count", type=int, default=600)
    fit = commands.add_parser("fit", help="fit a send_ns,recv_ns CSV (or - for stdin)")
    fit.add_argument("file")
    fit.add_argument("--windows", type=int, default=12)
    fit.add_argument("--quantile", type=float, default=.10)
    commands.add_parser("twins", help="check exact observational equivalence for two known clocks")
    args = parser.parse_args()
    try:
        if args.command == "simulate":
            pairs = trace(args.seed, args.ppm, args.scenario, args.span, args.count)
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(pairs)
        elif args.command == "fit":
            if args.file == "-":
                pairs = read_pairs(sys.stdin)
            else:
                with open(args.file, newline="", encoding="utf-8") as stream:
                    pairs = read_pairs(stream)
            print(json.dumps({"pairs": len(pairs), **estimate(pairs, args.windows, args.quantile)}, indent=2))
        else:
            a, b, delays = twins()
            report = {"pairs": len(a), "identical": a == b, "truth_ppm": [50, 0],
                      "min_delay_ns": list(map(min, zip(*delays))), **estimate(a)}
            print(json.dumps(report, indent=2))
            return int(a != b or min(report["min_delay_ns"]) < 0)
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
