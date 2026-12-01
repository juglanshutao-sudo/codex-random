"""Command-line laboratory for finite population endpoints."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

from audit import audit
from experiment import study, write_rows
from horizon import infer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    fit = commands.add_parser("estimate", help="infer endpoint from unique positive labels")
    fit.add_argument("labels", type=int, nargs="+")
    fit.add_argument("--confidence", default="0.95", help="decimal or rational, e.g. 19/20")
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
