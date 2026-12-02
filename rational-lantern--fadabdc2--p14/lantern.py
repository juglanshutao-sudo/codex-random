"""Rational Lantern • find or check the smallest denominator in an interval."""
import argparse
import json
from fractions import Fraction
from math import floor
from pathlib import Path
import sys

from certificate import read_document, verify
from intervals import parse_interval
from solver import solve


def describe(doc):
    print("Interval", doc["interval"])
    if doc["result"] is None:
        print("Empty interval. An endpoint excludes the only possible point.")
        return
    result, proof = doc["result"], doc["proof"]
    print(f"Minimum denominator {result['denominator']}   Witness {result['witness']}")
    first, last = result["numerators"]
    if first != last:
        print(f"All winners: integers {first} through {last}, inclusive.")
    elif proof["kind"] == "farey":
        print(f"Farey neighbors {proof['lower']} and {proof['upper']}")
        print("Their denominators add to the minimum. Only their mediant attains it.")
    else:
        print("The interval contains exactly one integer.")
    if doc["runs"]:
        print("Runs:", "  ".join(f"{side}×{count}" for side, count in doc["runs"]))


def explain(interval, doc):
    """Replay maximal jumps with their first excluded and first unskipped candidates."""
    describe(doc)
    if doc["proof"]["kind"] != "farey":
        return
    a, b = floor(interval.low), 1
    c, d = a + 1, 1
    print(f"Start with consecutive integers {a} and {c}.")
    for side, count in doc["runs"]:
        k = int(count)
        first = Fraction(a + c, b + d)
        if side == "lower":
            a, b = a + k * c, b + k * d
            excluded = Fraction(a, b)
        else:
            c, d = c + k * a, d + k * b
            excluded = Fraction(c, d)
        print(f"{side} × {k}: first excluded {first}, last excluded {excluded}; "
              f"bracket [{Fraction(a, b)}, {Fraction(c, d)}], next {Fraction(a+c, b+d)}.")
    print(f"Determinant {c*b - a*d}; denominator bound {b} + {d} = {b+d}.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    query = actions.add_parser("solve", help="find all minimum-denominator witnesses")
    query.add_argument("interval", help="exact endpoints, e.g. '(1/3,1/2]'")
    query.add_argument("--json", action="store_true", help="emit a replayable certificate")
    trace = actions.add_parser("explain", help="display each compressed proof step")
    trace.add_argument("interval")
    audit = actions.add_parser("check", help="verify a saved certificate against the original interval")
    audit.add_argument("interval")
    audit.add_argument("certificate", help="JSON file or - for stdin")
    args = cli.parse_args()
    try:
        interval = parse_interval(args.interval)
        if args.action == "explain":
            doc = solve(interval)
            verify(interval, doc)
            explain(interval, doc)
        elif args.action == "solve":
            doc = solve(interval)
            if args.json:
                print(json.dumps(doc, indent=2, ensure_ascii=True))
            else:
                describe(doc)
        else:
            if args.certificate == "-":
                doc = read_document(sys.stdin)
            else:
                with Path(args.certificate).open(encoding="utf-8") as stream:
                    doc = read_document(stream)
            verify(interval, doc)
            print(f"Verified {interval}")
    except (ValueError, OSError) as exc:
        cli.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
