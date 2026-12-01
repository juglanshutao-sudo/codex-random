#!/usr/bin/env python3
"""Delay Ladder command-line laboratory."""
import argparse
import json
from pathlib import Path

from model import response
from study import run, traces, write_csv


def numbers(text):
    try:
        return [float(value) for value in text.split(",")]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected comma-separated numbers") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    study = commands.add_parser("study", help="reproduce the registered 36-case experiment")
    study.add_argument("--out", required=True, type=Path, help="directory for CSV tables and summary JSON")
    case = commands.add_parser("case", help="analyze a custom series R, shunt C network")
    case.add_argument("--r-ohm", required=True, type=numbers, help="source-to-output resistors, e.g. 500,500")
    case.add_argument("--c-pf", required=True, type=numbers, help="total shunt C for each stage, e.g. 0.5,1.5")
    case.add_argument("--trace", type=Path, help="optional waveform CSV destination")
    args = parser.parse_args()
    try:
        if args.command == "study":
            report = run(args.out)
            print(json.dumps(report, indent=2))
            return 0 if all(report["checks"].values()) else 1
        model = response(args.r_ohm, args.c_pf)
        if args.trace:
            write_csv(args.trace, traces(model, "custom"))
        print(json.dumps(model.measures(), indent=2, allow_nan=False))
        return 0
    except (ValueError, OverflowError, FloatingPointError, OSError) as exc:
        parser.exit(2, f"delay-ladder: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
