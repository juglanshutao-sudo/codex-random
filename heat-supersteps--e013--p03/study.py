"""Run the preregistered matrix or compare one user-selected setting."""
import argparse
import csv
import math
from pathlib import Path

from heat import METHODS, REFINEMENTS, case, compare, prefixes, stages


def write_csv(rows, path):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check_compare_budget(n, total):
    """Bound the registered real-space sweep before allocating arrays or rounding cycles."""
    budget = 200_000_000  # scalar grid-point updates over three initial conditions
    num, den = total.as_integer_ratio()
    if 3*n > budget or 3*n*32*2*n*n*num > budget*den:
        raise ValueError("grid and time exceed the CLI budget of 200 million grid-point updates")
    work = 0
    for _, s, nu in METHODS:
        length = stages(n, s, nu).sum()
        counts = {math.ceil(r*total/length) for r in REFINEMENTS}
        work += 3*n*s*sum(counts)
    if work > budget:
        raise ValueError(f"requested {work} grid-point updates; CLI budget is {budget}, reduce n or time")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    all_cases = sub.add_parser("run", help="reproduce the complete study")
    all_cases.add_argument("--out", type=Path, default=Path("results"))
    one = sub.add_parser("compare", help="compare candidates at a given mesh, end time and tolerance")
    one.add_argument("--n", type=int, required=True)
    one.add_argument("--time", type=float, required=True)
    one.add_argument("--tol", type=float, required=True)
    one.add_argument("--field", choices=("low", "high", "mixed"), default="mixed")
    args = parser.parse_args()
    if args.command == "compare":
        if args.n < 4 or args.n % 2 or not all(math.isfinite(x) and x > 0 for x in (args.time, args.tol)):
            parser.error("require even n >= 4, positive finite time and tolerance")
        try:
            check_compare_budget(args.n, args.time)
        except ValueError as exc:
            parser.error(str(exc))
        rows = case(args.n, "custom", args.time)
        result, = compare([r for r in rows if r["field"] == args.field], [args.tol])
        for key, val in result.items():
            print(f"{key:14} {val if val is not None else 'no qualifying candidate'}")
        return
    args.out.mkdir(parents=True, exist_ok=True)
    rows, traces = [], []
    for n in (64, 128):
        for label, total in (("fixed", 0.008), ("early", 4/n**2)):
            rows.extend(case(n, label, total))
        traces.extend(prefixes(n))
    matches = compare(rows, (0.01, 0.0001))
    write_csv(rows, args.out / "runs.csv")
    write_csv(matches, args.out / "matched.csv")
    write_csv(traces, args.out / "stages.csv")
    invalid = sum(not row["verified"] for row in rows)
    print(f"{len(rows)} candidate records, {len(matches)} paired comparisons, {len(traces)} stage records")
    print(f"{invalid} invalid candidates; max modal gap {max(r['modal_gap'] for r in rows):.4g}")
    if invalid:
        raise SystemExit("Independent modal verification failed; inspect runs.csv")


if __name__ == "__main__":
    main()
