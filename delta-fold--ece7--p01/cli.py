"""Run the registered scan or examine a caller's sequence."""
import argparse
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

from study import analyze, grid, summarize


def trace(stream, radius, limit):
    """Inspect successive overlapping triples, without assuming a known limit."""
    if radius < 0:
        raise ValueError("radius must be nonnegative")
    values = []
    for line_number, line in enumerate(stream, 1):
        token = line.partition("#")[0].strip()
        if not token:
            continue
        try:
            values.append(Fraction(token))
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError(f"invalid rational on line {line_number}: {token!r}") from error
    if len(values) < 3:
        raise ValueError("at least three finite rational values are required")
    keys = ("a", "b", "c", "curvature", "observed_result", "rounded_input_result",
            "binary_result", "binary_status", "input_rounding_shift", "arithmetic_shift",
            "radius", "perturbation_bound", "limit", "raw_error", "fold_error", "error_factor")
    for n in range(len(values) - 2):
        row = analyze(values[n:n+3], 0, limit, radius)
        yield {"n": n, **{key: row[key] for key in keys}}


def as_rational(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("expected a finite integer, decimal or fraction") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="emit the preregistered grid as exact CSV")
    scan.add_argument("--summary", action="store_true", help="emit hypothesis counts as JSON")
    inspect = commands.add_parser("trace", help="inspect a text file, one rational per line")
    inspect.add_argument("input", type=Path)
    inspect.add_argument("--radius", type=as_rational, default=Fraction(0),
                         help="absolute uncertainty of each input coordinate (default 0)")
    inspect.add_argument("--limit", type=as_rational, help="known target for absolute error")
    args = parser.parse_args()
    try:
        if args.command == "scan":
            rows = list(grid())
            if args.summary:
                print(json.dumps(summarize(rows), indent=2))
                return
        else:
            with args.input.open(encoding="utf-8") as stream:
                rows = list(trace(stream, args.radius, args.limit))
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    except (OSError, ValueError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
