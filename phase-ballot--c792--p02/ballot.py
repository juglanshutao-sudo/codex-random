#!/usr/bin/env python3
"""Phase Ballot. Compare integer and parabolic readings of one spectral peak."""
import argparse
import csv
from dataclasses import asdict
import json
import sys
from contextlib import nullcontext
from pathlib import Path

from supplement import run as run_supplement
from spectral import estimate
from study import SPEC, experiment, frame_for, offsets_for


def read_samples(source):
    context = nullcontext(sys.stdin) if source == "-" else open(source, newline="", encoding="utf-8-sig")
    with context as stream:
        data = []
        for index, row in enumerate(csv.reader(stream), 1):
            if row == ["sample"] and index == 1:
                continue
            if not row:
                continue
            if len(row) != 1:
                raise ValueError(f"line {index}: expected one sample per row")
            try:
                data.append(float(row[0]))
            except ValueError as exc:
                raise ValueError(f"line {index}: expected a numeric sample") from exc
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    measure = commands.add_parser("estimate", help="read one real channel, optional 'sample' CSV header")
    measure.add_argument("input", help="one-column CSV or '-' for stdin")
    measure.add_argument("--rate", type=float, required=True, help="sampling rate in Hz")
    measure.add_argument("--window", choices=SPEC["windows"], default="hann")
    study = commands.add_parser("study", help="write paired rows, summary and tests of the frozen criteria")
    study.add_argument("output", type=Path, help="new results directory")
    study.add_argument("--seed", type=int, default=SPEC["seed"])
    secondary = commands.add_parser("supplement", help="run the matched control and endpoint sweep")
    secondary.add_argument("output", type=Path, help="new results directory")
    replay = commands.add_parser("frame", help="reconstruct a study frame as CSV on standard output")
    replay.add_argument("condition", choices=[c["name"] for c in SPEC["conditions"]])
    replay.add_argument("offset", type=float, help="offset in FFT bins from the registered grid")
    replay.add_argument("replicate", type=int, help="replicate from 0 to 47")
    replay.add_argument("--seed", type=int, default=SPEC["seed"])
    args = parser.parse_args()
    try:
        if getattr(args, "seed", 0) < 0:
            raise ValueError("seed must be nonnegative")
        if args.action == "estimate":
            result = asdict(estimate(read_samples(args.input), args.rate, args.window))
        elif args.action == "study":
            result = experiment(args.output, args.seed)
        elif args.action == "supplement":
            result = run_supplement(args.output)
        else:
            ci = next(i for i, c in enumerate(SPEC["conditions"]) if c["name"] == args.condition)
            offsets = offsets_for(SPEC["conditions"][ci])
            if args.offset not in offsets:
                raise ValueError(f"choose one of these offsets: {offsets}")
            _, samples = frame_for(ci, offsets.index(args.offset), args.replicate, args.seed)
            print("sample")
            for sample in samples:
                print(repr(float(sample)))
            return
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"phase-ballot: {exc}\n")


if __name__ == "__main__":
    main()
