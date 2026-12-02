"""Command-line entry point for Scar Front."""
import argparse
import json
from pathlib import Path

from experiment import benchmark
from lcs import METHODS, dense, match_count
from supplemental import run_study


def run():
    parser = argparse.ArgumentParser(description="Measure exact longest common subsequences.")
    actions = parser.add_subparsers(dest="action", required=True)
    compare = actions.add_parser("compare", help="Inspect an individual pair.")
    compare.add_argument("left")
    compare.add_argument("right")
    compare.add_argument("--lines", action="store_true",
                         help="Treat arguments as UTF-8 files and compare whole lines.")
    bench = actions.add_parser("bench", help="Run the complete preregistered experiment.")
    bench.add_argument("directory", help="New directory for raw data and results.")
    supplement = actions.add_parser("supplement", help="Run a balanced replication or focused density study.")
    supplement.add_argument("study", choices=("balanced", "resolution"))
    supplement.add_argument("directory", help="New directory for raw data and results.")
    args = parser.parse_args()
    try:
        if args.action == "bench":
            summary = benchmark(args.directory)
            fields = ("cases", "solver_disagreements", "solver_trial_disagreements",
                      "H1_workload", "H2_endpoints", "H3_order_change")
            result = {k: summary[k] for k in fields}
        elif args.action == "supplement":
            summary = run_study(args.study, args.directory)
            result = {k: summary[k] for k in ("study", "cases", "batches", "timed_calls")}
        else:
            left, right = args.left, args.right
            if args.lines:
                left, right = [Path(p).read_text(encoding="utf8").splitlines()
                               for p in (left, right)]
            product = len(left) * len(right)
            r = match_count(left, right)
            result = {"left_length": len(left), "right_length": len(right),
                      "matching_pairs": r, "density": r / product if product else 0,
                      "oracle": dense(left, right),
                      "scores": {k: fn(left, right) for k, fn in METHODS.items()}}
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    run()
