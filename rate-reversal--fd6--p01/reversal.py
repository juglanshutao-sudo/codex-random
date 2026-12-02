"""Command-line entry point for Rate Reversal."""
import argparse
import csv
import json
from pathlib import Path
import sys

from rates import load_table, audit
from study import run


def main():
    parser = argparse.ArgumentParser(description="Audit crude and standardized binary rates using exact fractions.")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="read a stratified count CSV and emit an exact JSON audit")
    analyze.add_argument("table", type=Path)
    study = commands.add_parser("study", help="run all 7,500 registered cases and write trial CSV and JSON summary")
    study.add_argument("directory", type=Path, help="output directory (replaces trials.csv and summary.json)")
    args = parser.parse_args()
    try:
        if args.command == "analyze":
            with args.table.open(newline="", encoding="utf-8-sig") as f:
                result = audit(load_table(f))
        else:
            result = run(args.directory)
        print(json.dumps(result, indent=2, default=str, sort_keys=True))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"rate-reversal: {exc}\n")


if __name__ == "__main__":
    main()
