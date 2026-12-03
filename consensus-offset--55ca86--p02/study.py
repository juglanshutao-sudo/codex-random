#!/usr/bin/env python3
"""Paired Monte Carlo study of internally and externally centered scores."""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from consensus import METHODS

NORMAL = NormalDist()


def score_arrays(values):
    """values = rounds x labs. Median deletions use central order statistics."""
    n = values.shape[1]
    average = values.mean(axis=1, keepdims=True)
    residual = values - average
    ordered = np.sort(values, axis=1)
    mid = n // 2
    left = ordered[:, mid-1:mid]
    middle = ordered[:, mid:mid+1]
    if n % 2:
        right = ordered[:, mid+1:mid+2]
        inside = middle
        outside = np.where(values < middle, (middle + right) / 2,
                           np.where(values > middle, (left + middle) / 2, (left + right) / 2))
    else:
        inside = (left + middle) / 2
        outside = np.where(values <= left, middle, left)
    return dict(zip(METHODS, (residual, residual * n / (n-1), values-inside, values-outside, values)))


def mean_se(per_round):
    return float(per_round.mean()), float(per_round.std(ddof=1) / math.sqrt(len(per_round)))


def formula(method, n, k, delta, group, threshold):
    if method.startswith("median"):
        return ""
    shift = delta if group == "shifted" else 0.0
    if method == "external":
        mu, sd = shift, 1
    else:
        multiplier = 1.0 if method == "mean_in" else n / (n - 1)
        mu = (shift - k * delta / n) * multiplier
        sd = math.sqrt((n - 1) / n) * multiplier
    # Sum lower and upper tails without subtracting near-one tail probabilities.
    flags = NORMAL.cdf((-threshold-mu) / sd) + NORMAL.cdf((mu-threshold) / sd)
    return 1-flags if group == "shifted" else flags


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(noise, sizes, delta, threshold, destination):
    rates, paired, quantiles, checks = [], [], [], []
    for n in sizes:
        base = noise[:, :n]
        null_scores = score_arrays(base)
        for method, scores in null_scores.items():
            # Marginal score distribution; pooling describes quantiles only, no iid-lab CI.
            q = np.quantile(scores, [0.025, 0.5, 0.975])
            quantiles.append([n, method, *q, scores.std()])
        for k in sorted({0, 1, n//2, n}):
            data = base.copy()
            data[:, :k] += delta
            scores = score_arrays(data)
            if k == n:
                for method, values in scores.items():
                    expected = delta if method == "external" else 0.0
                    error = np.abs(values - null_scores[method] - expected).max()
                    checks.append([n, k, method, "common_shift_max_error", error, 2e-12, int(error <= 2e-12)])
            for group, columns in (("shifted", slice(0, k)), ("unshifted", slice(k, n))):
                group_size = k if group == "shifted" else n - k
                if not group_size:
                    continue
                by_method = {}
                metric = "miss" if group == "shifted" else "false_alarm"
                for method, values in scores.items():
                    flags = np.abs(values[:, columns]) >= threshold
                    events = ~flags if group == "shifted" else flags
                    per_round = events.mean(axis=1)
                    by_method[method] = per_round
                    rate, se = mean_se(per_round)
                    analytic = formula(method, n, k, delta, group, threshold)
                    rates.append([n, k, group, method, metric, group_size, len(data), rate, se, analytic])
                    if analytic != "":
                        error, tolerance = abs(rate-analytic), 5*se + 0.0002
                        checks.append([n, k, method, metric+"_analytic", error, tolerance, int(error <= tolerance)])
                    if group == "unshifted":
                        value, se_any = mean_se(events.any(axis=1))
                        rates.append([n, k, group, method, "any_false_alarm_round", group_size, len(data), value, se_any, ""])
                for center in ("mean", "median"):
                    differences = by_method[center+"_out"] - by_method[center+"_in"]
                    difference, se_difference = mean_se(differences)
                    paired.append([n, k, group, center, metric, difference, se_difference])
    write_csv(destination/"rates.csv", ["n","shifted_labs","group","method","metric","labs_in_group","rounds","rate","mcse_rounds","analytic"], rates)
    write_csv(destination/"paired.csv", ["n","shifted_labs","group","center","metric","out_minus_in","mcse_rounds"], paired)
    write_csv(destination/"null_distribution.csv", ["n","method","q025","q50","q975","sd"], quantiles)
    write_csv(destination/"checks.csv", ["n","shifted_labs","method","criterion","error","bound","passed"], checks)
    return all(row[-1] for row in checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[5, 10, 20, 30])
    parser.add_argument("--rounds", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--delta", type=float, default=2.5, help="nonzero shift in assessment-SD units")
    parser.add_argument("--threshold", type=float, default=2.0)
    parser.add_argument("--out", required=True, type=Path, help="new or empty directory")
    parser.add_argument("--replay", type=Path, help="use saved .npy.gz noise matching --sizes and --rounds")
    args = parser.parse_args()
    sizes = sorted(set(args.sizes))
    if min(sizes) < 2 or not 2 <= args.rounds or max(sizes)*args.rounds > 4000000:
        parser.error("need >=2 labs, >=2 rounds and <=4 million draws")
    if args.seed < 0 or not math.isfinite(args.delta) or not 0 < abs(args.delta) <= 1000:
        parser.error("require nonnegative seed and 0 < |delta| <= 1000")
    if not math.isfinite(args.threshold) or args.threshold <= 0:
        parser.error("threshold must be finite and positive")
    try:
        if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
            raise ValueError("destination must be new or empty")
        shape = (args.rounds, max(sizes))
        if args.replay:
            with gzip.open(args.replay, "rb") as source:
                noise = np.load(source, allow_pickle=False)
            if noise.shape != shape or noise.dtype != np.float64 or not np.all(np.isfinite(noise)):
                raise ValueError("noise must be a finite float64 array with the requested shape")
        else:
            noise = np.random.Generator(np.random.PCG64(args.seed)).standard_normal(shape)
        args.out.mkdir(parents=True, exist_ok=True)
        if not args.replay:
            with (args.out/"noise.npy.gz").open("wb") as stream:
                with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as target:
                    np.save(target, noise, allow_pickle=False)
        metadata = dict(sizes=sizes, rounds=args.rounds, delta=args.delta, threshold=args.threshold,
                        noise_source="replay" if args.replay else "PCG64", seed=None if args.replay else args.seed,
                        numpy=np.__version__, reference=0, scale=1, shape=shape)
        (args.out/"design.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
        ok = run(noise, sizes, args.delta, args.threshold, args.out)
    except (OSError, ValueError, EOFError) as exc:
        parser.exit(2, f"study error: {exc}\n")
    print(f"{args.rounds} paired rounds; sizes {sizes}; analytic and invariance checks: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
