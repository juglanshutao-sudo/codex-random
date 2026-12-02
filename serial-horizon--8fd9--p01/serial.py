"""Command-line laboratory for finite population endpoints."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

from audit import audit
from experiment import study, write_rows
from horizon import infer
from sequence import monitor, joint_counts, stopping_replays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    fit = commands.add_parser("estimate", help="infer endpoint from unique positive labels")
    fit.add_argument("labels", type=int, nargs="+")
    fit.add_argument("--confidence", default="0.95", help="decimal or rational, e.g. 19/20")
    watch = commands.add_parser("monitor", help="replay ordered labels using a planned maximum number of looks")
    watch.add_argument("labels", type=int, nargs="+")
    watch.add_argument("--horizon", type=int, required=True, help="maximum looks chosen before sampling")
    watch.add_argument("--confidence", default="0.95")
    seq = commands.add_parser("sequential-study", help="exact simultaneous coverage and stopping-policy study")
    seq.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("audit", help="enumerate all subsets for N=1..12")
    check.add_argument("--csv", type=Path, help="write every verification cell as CSV")
    run = commands.add_parser("study", help="compare exact probabilities and seeded simulations")
    run.add_argument("--draws", default=2000, type=int, help="draws per scenario/sample size")
    run.add_argument("--seed", default=20261202, type=int)
    run.add_argument("--out", required=True, type=Path, help="directory for two CSV files")
    args = parser.parse_args()
    try:
        if args.action == "estimate":
            result = infer(args.labels, Fraction(args.confidence))
        elif args.action == "monitor":
            result = monitor(args.labels, args.horizon, Fraction(args.confidence))
        elif args.action == "sequential-study":
            args.out.mkdir(parents=True, exist_ok=True)
            rows = []
            for n, horizon, confidence in ((20, 2, Fraction(4, 5)), (100, 10, Fraction(19, 20))):
                for method in ("per_look", "equal_spend"):
                    rows.extend(joint_counts(n, horizon, confidence, method))
            replays = stopping_replays()
            write_rows(args.out / "sequential.csv", rows)
            write_rows(args.out / "stopping.csv", replays)
            result = dict(coverage_rows=len(rows), stopping_replays=len(replays), output=str(args.out))
        elif args.action == "audit":
            rows = audit()
            if args.csv:
                write_rows(args.csv, rows)
            result = dict(passed_cells=len(rows), distinct_subsets=sum(r["total"] for r in rows[::3]))
        else:
            hist, summary = study(args.draws, args.seed)
            args.out.mkdir(parents=True, exist_ok=True)
            write_rows(args.out / "maxima.csv", hist)
            write_rows(args.out / "summary.csv", summary)
            result = dict(conditions=len(summary) // 2, draws_per_condition=args.draws,
                          hist_rows=len(hist), output=str(args.out))
    except (ValueError, ZeroDivisionError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
