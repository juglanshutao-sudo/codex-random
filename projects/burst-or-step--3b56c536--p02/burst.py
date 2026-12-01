"""Offline instrument regime fitting and reproducible burst experiments."""
import argparse
import json
import sys
from pathlib import Path

from segment import fit

ROOT = Path(__file__).resolve().parent


def compare(record):
    if not isinstance(record, dict):
        raise ValueError("expected an object")
    missing = {"samples", "levels", "penalty", "cap", "min_length"} - record.keys()
    if missing:
        raise ValueError("missing fields: " + ", ".join(sorted(missing)))
    if record["cap"] is None:
        raise ValueError("cap must be a positive number")
    return {name: fit(record["samples"], record["levels"], record["penalty"],
                      record["min_length"], cap)
            for name, cap in [("squared", None), ("capped", record["cap"])]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    single = subs.add_parser("fit", help="compare both losses on a JSON record")
    single.add_argument("record", type=Path)
    sweep = subs.add_parser("study", help="run paired synthetic trials into a directory")
    sweep.add_argument("output", type=Path)
    sweep.add_argument("--protocol", type=Path, default=ROOT / "protocol.json")
    args = parser.parse_args()
    try:
        if args.action == "fit":
            print(json.dumps(compare(json.loads(args.record.read_text())), indent=2))
        else:
            from study import run
            result = run(json.loads(args.protocol.read_text()), args.output)
            print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as exc:
        parser.exit(2, f"burst: {exc}\n")


if __name__ == "__main__":
    main()
