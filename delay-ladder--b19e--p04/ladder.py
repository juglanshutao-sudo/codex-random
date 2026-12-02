#!/usr/bin/env python3
"""Delay Ladder command-line laboratory."""
import argparse
import json
from pathlib import Path

from model import response
from moments import estimate, run_moments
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
    approx = commands.add_parser("estimate", help="estimate terminal t50 directly from two component moments")
    extension = commands.add_parser("compare", help="compare three predictors on 36 registered and 18 additional circuits")
    extension.add_argument("--out", required=True, type=Path)
    for cmd in (case, approx):
        cmd.add_argument("--r-ohm", required=True, type=numbers, help="source-to-output resistors, e.g. 500,500")
        cmd.add_argument("--c-pf", required=True, type=numbers, help="total shunt C for each stage, e.g. 0.5,1.5")
    case.add_argument("--trace", type=Path, help="optional waveform CSV destination")
    args = parser.parse_args()
    try:
        if args.command == "study":
            report = run(args.out)
            print(json.dumps(report, indent=2))
            return 0 if all(report["checks"].values()) else 1
        if args.command == "compare":
            report = run_moments(args.out)
            print(json.dumps(report, indent=2))
            return 0 if report["moment_identity_passed"] else 1
        if args.command == "estimate":
            print(json.dumps(estimate(args.r_ohm, args.c_pf), indent=2, allow_nan=False))
            return 0
        model = response(args.r_ohm, args.c_pf)
        signals = model.measures()
        signals["evaluation"] = "phase_chain" if model.phase_generator is not None else "modal"
        if args.trace:
            samples = traces(model, "custom")
            volts = [row["output_V"] for row in samples]
            if min(volts) < -1e-9 or max(volts) > 1 + 1e-9 or any(b < a - 1e-9 for a, b in zip(volts, volts[1:])):
                raise ValueError("waveform failed passive range or monotonicity checks")
            write_csv(args.trace, samples)
        print(json.dumps(signals, indent=2, allow_nan=False))
        return 0
    except (ValueError, OverflowError, FloatingPointError, OSError) as exc:
        parser.exit(2, f"delay-ladder: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
