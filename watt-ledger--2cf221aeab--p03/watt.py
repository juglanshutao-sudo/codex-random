#!/usr/bin/env python3
"""Watt Ledger · compare irrevocable one-Wh allocation paths."""
import argparse
import json
import sys
from pathlib import Path

from experiment import experiment, solve


def read_input(path):
    # Bound input bytes before parsing even for stdin.
    if path == "-":
        data = sys.stdin.buffer.read(4_000_001)
    else:
        with open(path, "rb") as stream:
            data = stream.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError("input exceeds 4 MB")
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(required=True, dest="action")
    replay = cmds.add_parser("replay", help="compare policies on a JSON array of weight vectors")
    replay.add_argument("input", help="JSON file, or - for stdin")
    replay.add_argument("--trace", action="store_true", help="include every award and exact prefix errors")
    replay.add_argument("--online-only", action="store_true", help="omit the finite-horizon optimal DP")
    study = cmds.add_parser("study", help="reproduce exhaustive study, raw CSV and witnesses")
    study.add_argument("directory", type=Path, help="new directory for study outputs")
    args = parser.parse_args()
    try:
        if args.action == "replay":
            value = solve(read_input(args.input), not args.online_only, args.trace)
        else:
            args.directory.mkdir(parents=True, exist_ok=False)
            results = experiment(args.directory)
            value = {k: results[k] for k in ("domain_size", "largest_gap_Wh", "H1_equal_on_domain", "H2_below_half")}
        print(json.dumps(value, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"watt: {exc}\n")


if __name__ == "__main__":
    main()
