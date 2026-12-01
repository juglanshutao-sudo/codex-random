#!/usr/bin/env python3
"""Raking Bench: fit a table or replay the paired experiment."""
import argparse
import json
import sys
from pathlib import Path

from raking import compare
from study import experiment, witness


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    fit = commands.add_parser("fit", help="compare a single sweep and IPF")
    fit.add_argument("input", help="JSON document or '-' for standard input")
    fit.add_argument("--max-sweeps", type=int, default=500)
    fit.add_argument("--tolerance", type=float, default=1e-10)
    commands.add_parser("witness", help="show two different truths with identical margins")
    study = commands.add_parser("study", help="run the 256 preregistered paired trials")
    study.add_argument("out", help="result directory")
    args = parser.parse_args(argv)
    code = 0
    try:
        if args.action == "fit":
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf8")
            data = json.loads(raw)
            if not isinstance(data, dict) or not {"seed", "rows", "columns"} <= data.keys():
                raise ValueError("JSON object must contain seed, rows and columns")
            result = compare(data["seed"], data["rows"], data["columns"], args.tolerance, args.max_sweeps)
            if result["status"] == "infeasible" or result["ipf"]["status"] != "converged":
                code = 3
        elif args.action == "study":
            result = experiment(args.out)
        else:
            result = witness()
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OverflowError, OSError) as error:
        print(f"raking-bench: {error}", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
