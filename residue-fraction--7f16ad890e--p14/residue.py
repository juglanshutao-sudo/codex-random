#!/usr/bin/env python3
"""Command line for a replayable bounded rational reconstruction."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from ledger import solve
from records import load, validate
from replay import verify


def save_json(path, value):
    payload = json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    if path is None:
        sys.stdout.write(payload)
        return
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix="." + path.name + ".", delete=False) as handle:
            temp_path = Path(handle.name)
            handle.write(payload)
        os.replace(temp_path, path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def describe(book):
    request = book["request"]
    print(f"Bounded reconstruction   |n| <= {request['max_num']},  1 <= d <= {request['max_den']}")
    print("\nImage   congruence         gcd   gain   canonical residue / effective modulus")
    for i, (item, row) in enumerate(zip(request["images"], book["crt"]), 1):
        relation = f"{row['normalized']} mod {item['modulus']}"
        if "x" in row:
            gain = item["modulus"] // row["gcd"]
            contribution = str(gain) if gain > 1 else "1*"
            result = f"{row['x']} / {row['modulus']}"
        else:
            contribution = "—"
            result = f"conflict: difference mod gcd = {row['difference_mod_gcd']}"
        print(f"{i:5d}   {relation:16} {row['gcd']:4d}   {contribution:>4}   {result}")
    print("gain = multiplier in the effective modulus; 1* = redundant consistent observation")
    print(f"\nStrict uniqueness threshold   M > {book['strict_threshold']}")
    if book["probe"] is not None:
        print("Euclidean divisions          [quotient, remainder, residue coefficient]")
        for row in book["euclid"]:
            print(f"                             {row}")
        probe = book["probe"]
        print(f"Stopped at                   {probe['numerator']}/{probe['denominator']}")
        print(f"gcd(n,d), gcd(d,M)           {probe['reduced_gcd']}, {probe['denominator_modulus_gcd']}")
    print(f"Holdouts checked             {len(book['holdout_checks'])} of {len(request['holdouts'])}")
    for row in book["holdout_checks"]:
        print(f"  mod {row['modulus']}: observed {row['observed']}, predicted {row['predicted']},"
              f" gcd(d,m)={row['denominator_gcd']} [{row['result']}]")
    print(f"\n{book['status'].upper()}   {book['reason']}")
    if book["fraction"] is not None:
        n, d = book["fraction"]
        print(f"Recovered fraction: {n}/{d}")


def omission_report(request):
    """Compare single-row omissions; keep training and holdout roles fixed."""
    validate(request)
    baseline = solve(request)
    trials = []
    for group in ("images", "holdouts"):
        rows = request[group]
        for index, removed in enumerate(rows):
            result = {"group": group, "row": index + 1, **removed}
            remaining = rows[:index] + rows[index + 1:]
            if group == "images" and not remaining:
                result.update(status="untestable", reason="no_training_images", fraction=None)
            else:
                subset = dict(request, **{group: remaining})
                book = solve(subset)
                verify(subset, book)
                result.update(status=book["status"], reason=book["reason"],
                              fraction=book["fraction"])
            trials.append(result)
    return {"format": "residue-omissions/1", "baseline": baseline["status"],
            "baseline_reason": baseline["reason"], "trials": trials}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("solve", help="reconstruct and emit a JSON certificate")
    run.add_argument("input", type=Path)
    run.add_argument("-o", "--output", type=Path, help="atomic file output (default: stdout)")
    for name, desc in (("verify", "replay a certificate against its original input"),
                       ("show", "verify and display a human-readable reconstruction")):
        cmd = commands.add_parser(name, help=desc)
        cmd.add_argument("input", type=Path)
        cmd.add_argument("certificate", type=Path)
    diagnose = commands.add_parser("omit-one", help="test every single observation omission")
    diagnose.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        request = load(args.input)
        if args.command == "omit-one":
            save_json(None, omission_report(request))
            return 0
        if args.command == "solve":
            if args.output is not None and args.output.resolve() == args.input.resolve():
                raise ValueError("output would overwrite the input")
            book = solve(request)
            save_json(args.output, book)
            return 0 if book["status"] == "certified" else 3
        book = load(args.certificate)
        status = verify(request, book)
        if args.command == "show":
            describe(book)
        else:
            print(f"valid transcript: {status} ({book['reason']})")
        return 0
    except (OSError, ValueError, RecursionError) as failure:
        print(f"error: {failure}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
