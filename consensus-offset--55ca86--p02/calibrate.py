#!/usr/bin/env python3
"""Replay matched arithmetic-mean cutoffs on the frozen normal draws."""
import argparse
import gzip
import math
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np

from study import mean_se, write_csv


def literal_scores(x):
    n = x.shape[1]
    inside = x - x.mean(axis=1, keepdims=True)
    outside = np.empty_like(x)
    for j in range(n):
        outside[:, j] = x[:, j] - np.delete(x, j, axis=1).mean(axis=1)
    return abs(inside), abs(outside)


def matched_flags(x, inside, outside, cutoff):
    n = x.shape[1]
    outside_cut = cutoff * n / (n-1)
    left, right = inside >= cutoff, outside >= outside_cut
    # The definition is an inclusive comparison to a canonical binary64 cutoff.
    # Re-evaluate only possible rounding boundaries with exact input fractions.
    radius = 16 * np.finfo(float).eps * (1 + np.abs(x).max(axis=1, keepdims=True)) * n
    close = (abs(inside-cutoff) <= radius) | (abs(outside-outside_cut) <= radius)
    for i, j in zip(*np.nonzero(close)):
        row = [Fraction.from_float(float(a)) for a in x[i]]
        cutoff_exact = Fraction.from_float(float(cutoff))
        left[i, j] = abs(row[j]-sum(row)/n) >= cutoff_exact
        right[i, j] = abs(row[j]-(sum(row)-row[j])/(n-1)) >= cutoff_exact*n/(n-1)
    return left, right, int(close.sum())


def analyze(noise, sizes, delta, threshold, alpha, dest):
    decisions, rates = [], []
    critical = NormalDist().inv_cdf(1-alpha/2)
    for n in sizes:
        for k in sorted({0, 1, n//2, n}):
            x = noise[:, :n].copy()
            x[:, :k] += delta
            inside, outside = literal_scores(x)
            scaled_discrepancy = np.max(abs(inside - outside*(n-1)/n))
            for rule, threshold_in in [
                ("same_number", threshold),
                ("match_original", threshold),
                ("normal_null_alpha", critical*math.sqrt((n-1)/n)),
            ]:
                threshold_out = threshold_in if rule == "same_number" else threshold_in*n/(n-1)
                if rule == "same_number":
                    flag_in, flag_out = inside >= threshold_in, outside >= threshold_out
                    boundary = 0
                else:
                    flag_in, flag_out, boundary = matched_flags(x, inside, outside, threshold_in)
                disagree = np.count_nonzero(flag_in != flag_out)
                decisions.append([n,k,rule,threshold_in,threshold_out,x.size,flag_in.sum(),flag_out.sum(),
                                  disagree,scaled_discrepancy,boundary])
                for group, columns, metric in [("shifted", slice(0,k), "miss"),
                                                ("unshifted", slice(k,n), "false_alarm")]:
                    if not flag_in[:,columns].size:
                        continue
                    a, b = flag_in[:,columns], flag_out[:,columns]
                    if metric == "miss":
                        a, b = ~a, ~b
                    round_a, round_b = a.mean(axis=1), b.mean(axis=1)
                    ai, ase = mean_se(round_a)
                    bo, bse = mean_se(round_b)
                    diff, dse = mean_se(round_b-round_a)
                    rates.append([n,k,rule,group,metric,ai,ase,bo,bse,diff,dse])
    write_csv(dest/"decisions.csv", ["n","k","rule","threshold_in","threshold_out","n_decisions","n_in",
                                     "n_out","disagree","max_abs_scaled_score_error","exact_boundary_pairs"], decisions)
    write_csv(dest/"rates.csv", ["n","k","rule","group","metric","rate_in","mcse_in","rate_out","mcse_out",
                                 "out_minus_in","mcse_paired"], rates)
    return all(r[8] == 0 for r in decisions if r[2] != "same_number")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--noise", type=Path, default=Path(__file__).resolve().parent/"evidence/v1/study/noise.npy.gz")
    p.add_argument("--sizes", type=int, nargs="+", default=[5,10,20,30])
    p.add_argument("--delta", type=float, default=2.5)
    p.add_argument("--threshold", type=float, default=2.0)
    p.add_argument("--alpha", type=float, default=.05)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        with gzip.open(args.noise, "rb") as stream:
            noise = np.load(stream, allow_pickle=False)
        if noise.ndim != 2 or noise.shape[0] < 2 or noise.dtype != np.float64 or not np.isfinite(noise).all():
            raise ValueError("need a finite float64 matrix of at least two rounds")
        if min(args.sizes)<2 or max(args.sizes)>noise.shape[1]:
            raise ValueError("sizes are outside the input matrix")
        if not 0 < args.alpha < 1 or not 0 < 1-args.alpha/2 < 1:
            raise ValueError("alpha must have a representable two-sided normal quantile")
        if not math.isfinite(args.delta) or not args.delta or not math.isfinite(args.threshold) or args.threshold <= 0:
            raise ValueError("need finite nonzero shift and finite positive threshold")
        args.out.mkdir(parents=True, exist_ok=True)
        if any(args.out.iterdir()):
            raise ValueError("output directory must be empty")
        ok = analyze(noise, sorted(set(args.sizes)), args.delta, args.threshold, args.alpha, args.out)
    except (OSError, ValueError, EOFError) as err:
        p.exit(2, f"calibration error: {err}\n")
    print(f"literal-deletion matched flags: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
