"""Replicate, audit or replay a registered Latin hypercube experiment."""

import argparse
import csv
import json
import math
import platform
import random
import statistics
import sys
import tempfile
from pathlib import Path

from orchard import components, design, model, stream_seed, theoretical_ratio

MASTER = 20261201
SHARES = (0.0, 0.5, 1.0)
TRUTH = 2.0
METHODS = ("iid", "lhs")
RAW_FIELDS = (
    "replicate", "iid_calls", "lhs_calls", "truth", "iid_est", "lhs_est",
    "iid_error", "lhs_error", "iid_sqerr", "lhs_sqerr", "lhs_minus_iid_sqerr",
)


def write_rows(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def paired_design(master, d, n, replicate):
    return {
        method: design(method, d, n, stream_seed(master, d, n, replicate, method))
        for method in METHODS
    }


def paired_rows(master, d, n, replicates):
    groups = {s: [] for s in SHARES}
    for rep in range(replicates):
        points = paired_design(master, d, n, rep)
        features = {m: [components(p) for p in points[m]] for m in METHODS}
        for s in SHARES:
            outputs = {m: [model(ab, s) for ab in features[m]] for m in METHODS}
            iid, lhs = (math.fsum(outputs[m]) / len(outputs[m]) for m in METHODS)
            i, l = iid - TRUTH, lhs - TRUTH
            row = (rep, len(outputs["iid"]), len(outputs["lhs"]), TRUTH, iid, lhs,
                   i, l, i * i, l * l, l * l - i * i)
            groups[s].append(dict(zip(RAW_FIELDS, row, strict=True)))
    return groups


def percentile(sorted_values, q):
    pos = q * (len(sorted_values) - 1)
    low, high = math.floor(pos), math.ceil(pos)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (pos - low)


def bootstrap_ratio(rows, resamples, seed):
    errors = [(r["iid_error"], r["lhs_error"], r["iid_sqerr"], r["lhs_sqerr"])
              for r in rows]
    rng = random.Random(seed)
    ratios = []
    size = len(rows)
    for _ in range(resamples):
        si = sl = ssi = ssl = 0.0
        for i, l, ii, ll in rng.choices(errors, k=size):
            si += i
            sl += l
            ssi += ii
            ssl += ll
        variance_iid_times_df = ssi - si * si / size
        if variance_iid_times_df <= 0:
            raise ValueError("degenerate IID bootstrap variance; increase replicates")
        ratios.append((ssl - sl * sl / size) / variance_iid_times_df)
    ratios.sort()
    return percentile(ratios, .025), percentile(ratios, .975)


def summarize(rows, master, d, n, share, resamples):
    variances = {m: statistics.variance(r[m + "_error"] for r in rows) for m in METHODS}
    ratio = variances["lhs"] / variances["iid"]
    lo, hi = bootstrap_ratio(rows, resamples, stream_seed(master, "bootstrap", d, n, share))
    return {
        "d": d, "n": n, "share": share, "replicates": len(rows),
        "iid_bias": statistics.mean(r["iid_error"] for r in rows),
        "lhs_bias": statistics.mean(r["lhs_error"] for r in rows),
        "iid_var": variances["iid"], "lhs_var": variances["lhs"],
        "iid_rmse": math.sqrt(statistics.mean(r["iid_sqerr"] for r in rows)),
        "lhs_rmse": math.sqrt(statistics.mean(r["lhs_sqerr"] for r in rows)),
        "mean_paired_delta_sqerr": statistics.mean(r["lhs_minus_iid_sqerr"] for r in rows),
        "ratio": ratio, "ci_low": lo, "ci_high": hi, "theory_ratio": theoretical_ratio(n, share),
    }


def run(output, master, dimensions, budgets, replicates, resamples):
    if any(d < 2 or d % 2 for d in dimensions) or min(budgets) < 2:
        raise ValueError("dimensions must be positive even integers, budgets >= 2")
    if replicates < 16 or resamples < 39:
        raise ValueError("use at least 16 replicates and 39 bootstrap resamples")
    if len(set(dimensions)) != len(dimensions) or len(set(budgets)) != len(budgets):
        raise ValueError("dimensions and budgets must be unique")
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        staging = Path(scratch) / "study"
        raw = staging / "raw"
        raw.mkdir(parents=True)
        summaries = []
        for d in dimensions:
            for n in budgets:
                for share, rows in paired_rows(master, d, n, replicates).items():
                    name = f"d{d}-n{n}-s{int(100 * share):03d}.csv"
                    write_rows(raw / name, RAW_FIELDS, rows)
                    summaries.append(summarize(rows, master, d, n, share, resamples))
        write_rows(staging / "summary.csv", summaries[0].keys(), summaries)
        manifest = {
            "master": master, "dimensions": dimensions, "budgets": budgets,
            "shares": SHARES, "replicates": replicates, "resamples": resamples,
            "interval": "paired percentile, linear quantiles 0.025 and 0.975",
            "python": platform.python_version(), "truth": TRUTH,
            "rng": "random.Random; SHA-256 UTF-8 slash-delimited labels, first 128 bits",
            "rows": len(summaries) * replicates,
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        staging.rename(output)
    return summaries


def replay(out, master, d, n, share, replicate):
    if d < 2 or d % 2 or n < 2 or replicate < 0 or not 0 <= share <= 1:
        raise ValueError("use positive even d, n >= 2, share in [0,1], replicate >= 0")
    fields = ["method", "run", "point"] + [f"x{i+1}" for i in range(d)] + ["A", "B", "f"]
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(fields)
    for method, points in paired_design(master, d, n, replicate).items():
        for i, point in enumerate(points):
            ab = components(point)
            writer.writerow([method, replicate, i, *point, *ab, model(ab, share)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    make = cmd.add_parser("run", help="produce paired raw data, summaries and manifest")
    make.add_argument("output", type=Path, help="a new directory")
    make.add_argument("--dimensions", type=int, nargs="+", default=[2, 8])
    make.add_argument("--budgets", type=int, nargs="+", default=[4, 16, 64])
    make.add_argument("--replicates", type=int, default=1024)
    make.add_argument("--resamples", type=int, default=511)
    show = cmd.add_parser("replay", help="write the point-by-point paired trial as CSV")
    show.add_argument("--d", type=int, default=2)
    show.add_argument("--n", type=int, default=4)
    show.add_argument("--share", type=float, default=1.0)
    show.add_argument("--replicate", type=int, default=0)
    for sub in (make, show):
        sub.add_argument("--seed", type=int, default=MASTER)
    args = parser.parse_args()
    try:
        if args.command == "run":
            results = run(args.output, args.seed, args.dimensions, args.budgets,
                          args.replicates, args.resamples)
            print(f"{len(results)} conditions × {args.replicates} paired replicates -> {args.output}")
        else:
            replay(sys.stdout, args.seed, args.d, args.n, args.share, args.replicate)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
