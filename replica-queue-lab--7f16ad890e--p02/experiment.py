"""Reproduce the preregistered paired experiment with the Python standard library."""

import argparse
import csv
import json
import sys
from math import sqrt
from pathlib import Path
from statistics import fmean, stdev

from model import estimate, jobs, replay

LOADS = (0.25, 0.5, 0.65, 0.8)
CORRELATIONS = (0.0, 0.25, 0.5, 1.0)
SEEDS = tuple(range(1001, 1013))
WARMUP = 2000
MEASURED = 20000
T_CRITICAL_11DF = 2.200985160082949


def csv_write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_case(rho, corr, seed, warmup, measured, trace_path=None):
    if measured < 1 or warmup < 0:
        raise ValueError("measured must be positive and warmup nonnegative")
    trace = list(replay(jobs(rho, corr, warmup + measured, seed)))
    if trace_path:
        csv_write(trace_path, trace)
    return dict(rho=rho, corr=corr, seed=seed, warmup=warmup, measured=measured,
                **estimate(trace, warmup, rho, corr))


def summarize(cell):
    """One independent observation per seed. Difference first, then interval."""
    if len(cell) != len(SEEDS):
        raise ValueError("the preregistered interval uses 12 independent paired runs")
    summary = dict(rho=cell[0]["rho"], corr=cell[0]["corr"], seed_pairs=len(cell))
    for metric in cell[0]:
        if metric in ("rho", "corr", "seed", "warmup", "measured"):
            continue
        values = [row[metric] for row in cell]
        center = fmean(values) if values[0] is not None else None
        summary[metric] = center
        if metric.startswith("delta_"):
            halfwidth = (T_CRITICAL_11DF * stdev(values) / sqrt(len(values))
                         if center is not None else None)
            summary[metric + "_lo"] = center - halfwidth if center is not None else None
            summary[metric + "_hi"] = center + halfwidth if center is not None else None
    return summary


def conclusion(row, metric, expected_sign):
    lo, hi = row[f"delta_{metric}_lo"], row[f"delta_{metric}_hi"]
    if lo <= 0 <= hi:
        return "inconclusive"
    return "supported" if (lo > 0) == (expected_sign > 0) else "refuted"


def batch(out):
    out.mkdir(parents=True, exist_ok=True)
    runs, cells = [], []
    for rho in LOADS:
        for corr in CORRELATIONS:
            cell = [run_case(rho, corr, seed, WARMUP, MEASURED) for seed in SEEDS]
            runs.extend(cell)
            cells.append(summarize(cell))
    csv_write(out / "paired-runs.csv", runs)
    csv_write(out / "grid.csv", cells)
    cases = {(row["rho"], row["corr"]): row for row in cells}
    decisions = []
    for name, key, metric, sign in (("H1", (0.25, 0.0), "p95", -1),
                                    ("H2", (0.65, 0.25), "mean", 1)):
        row = cases[key]
        decisions.append(dict(hypothesis=name, rho=key[0], corr=key[1], metric=metric,
                              mean_delta=row["delta_" + metric],
                              ci95_lower=row["delta_" + metric + "_lo"],
                              ci95_upper=row["delta_" + metric + "_hi"],
                              result=conclusion(row, metric, sign)))
    csv_write(out / "decisions.csv", decisions)
    for row in decisions:
        print("{hypothesis} {metric} difference {mean_delta:+.4f} "
              "[{ci95_lower:+.4f}, {ci95_upper:+.4f}] {result}".format(**row))
    print(f"{len(runs)} paired runs in {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    batch_parser = modes.add_parser("run", help="run the fixed 12-seed experiment")
    batch_parser.add_argument("--out", type=Path, required=True)
    one = modes.add_parser("case", help="inspect a user-selected scenario and optional job trace")
    one.add_argument("--rho", type=float, required=True, help="baseline offered load")
    one.add_argument("--corr", type=float, required=True, help="service correlation in [0,1]")
    one.add_argument("--seed", type=int, default=1001)
    one.add_argument("--warmup", type=int, default=WARMUP)
    one.add_argument("--measured", type=int, default=MEASURED)
    one.add_argument("--trace", type=Path, help="save every job, including warmup, as CSV")
    args = parser.parse_args()
    try:
        if args.command == "run":
            batch(args.out)
        else:
            result = run_case(args.rho, args.corr, args.seed, args.warmup,
                              args.measured, args.trace)
            print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f"experiment: {error}\n")


if __name__ == "__main__":
    main()
