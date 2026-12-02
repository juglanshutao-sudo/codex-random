"""Command-line entry point for Rate Reversal."""
import argparse
import csv
import json
from pathlib import Path
import sys

from mixture import target_mixture
from rates import load_table, audit
from study import run


def main():
    parser = argparse.ArgumentParser(description="Audit crude and standardized binary rates using exact fractions.")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="read a stratified count CSV and emit an exact JSON audit")
    analyze.add_argument("table", type=Path)
    mix = commands.add_parser("mix", help="find exact sign changes between two standard populations")
    mix.add_argument("table", type=Path)
    mix.add_argument("second_standard", type=Path, help="CSV with stratum,weight columns")
    study = commands.add_parser("study", help="run all 7,500 registered cases and write trial CSV and JSON summary")
    study.add_argument("directory", type=Path, help="output directory (replaces trials.csv and summary.json)")
    args = parser.parse_args()
    try:
        if args.command in ("analyze", "mix"):
            with args.table.open(newline="", encoding="utf-8-sig") as f:
                rows = load_table(f)
            if args.command == "mix":
                with args.second_standard.open(newline="", encoding="utf-8-sig") as f:
                    result = target_mixture(rows, f)
            else:
                result = audit(rows)
        else:
            result = run(args.directory)
        print(json.dumps(result, indent=2, default=str, sort_keys=True))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"rate-reversal: {exc}\n")


if __name__ == "__main__":
    main()
