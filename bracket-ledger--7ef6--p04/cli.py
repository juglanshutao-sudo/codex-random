"""User-facing command line for named functions."""
import argparse
import json
import sys
from cases import workloads
from ledger import METHODS, solve


def main():
    parser = argparse.ArgumentParser(description="Audit root-finding under a shared function-call cap.")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="show benchmark functions and initial brackets")
    run = sub.add_parser("solve", help="solve a named function and print a JSON evaluation ledger")
    run.add_argument("case")
    run.add_argument("--method", choices=METHODS, default="hybrid")
    run.add_argument("--bracket", type=float, nargs=2, metavar=("LO", "HI"))
    run.add_argument("--tolerance", type=float, default=1e-8, help="absolute full bracket width")
    run.add_argument("--budget", type=int, default=128, help="total function evaluations")
    args = parser.parse_args()
    cases = {case.id: case for case in workloads()}
    if args.action == "list":
        for case in cases.values():
            print(f"{case.id:<26} {case.group:<10} [{case.lo:g}, {case.hi:g}]")
        return 0
    if args.case not in cases:
        parser.error("unknown case; use 'list' to see names")
    case = cases[args.case]
    try:
        result = solve(case.function, *(args.bracket or (case.lo, case.hi)), method=args.method,
                       budget=args.budget, tolerance=args.tolerance)
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(dict(case=case.id, **result), allow_nan=False, indent=2))
    return 0 if result["status"] in {"exact", "width"} else 1


if __name__ == "__main__":
    sys.exit(main())
