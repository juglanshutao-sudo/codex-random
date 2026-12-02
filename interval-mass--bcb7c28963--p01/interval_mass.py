"""Turnbull likelihood for independent finite intervals (L, R]."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
from fractions import Fraction
import json
import math
import sys

import numpy as np


def fit(rows, tol=1e-7, max_iter=20000):
    """Fit grouped interval data. gap bounds the error in mean log likelihood."""
    if not math.isfinite(tol) or tol <= 0 or max_iter < 1:
        raise ValueError("tol and max_iter must be positive")
    counts = Counter(tuple(row) for row in rows)
    if not counts:
        raise ValueError("empty data")
    if any(not (math.isfinite(l) and math.isfinite(r) and 0 <= l < r)
           for l, r in counts):
        raise ValueError("each interval must have finite endpoints 0 <= L < R")
    left = {l for l, r in counts}
    right = {r for l, r in counts}
    edges = sorted(left | right)
    # A left endpoint followed immediately by a right endpoint is an
    # innermost interval. Moving to either neighboring cell loses a subject.
    cells = [(a, b) for a, b in zip(edges, edges[1:]) if a in left and b in right]
    ordered = sorted(counts)
    membership = np.array([[l <= a and b <= r for a, b in cells]
                           for l, r in ordered], dtype=float)
    frequency = np.array([counts[row] for row in ordered], dtype=float)
    weights = frequency / sum(frequency)
    mass = np.full(len(cells), 1.0 / len(cells))
    for step in range(max_iter + 1):
        covered = membership @ mass
        gradient = membership.T @ (weights / covered)
        gap = max(0.0, float(gradient.max() - 1))
        if gap <= tol or step == max_iter:
            break
        mass *= gradient
        mass /= mass.sum()
    return {"cells": cells, "mass": mass.tolist(), "n": sum(counts.values()),
            "iterations": step, "gap": gap, "tol": tol, "converged": gap <= tol,
            "loglik": float(frequency @ np.log(covered))}


def cdf(model, t):
    """Lower endpoint, uniform-within-cell representative, upper endpoint."""
    if not math.isfinite(t):
        raise ValueError("query time must be finite")
    lower = middle = upper = 0.0
    for (a, b), mass in zip(model["cells"], model["mass"]):
        if b <= t:
            lower += mass
            upper += mass
            middle += mass
        elif a < t:
            upper += mass
            middle += mass * ((t - a) / (b - a))
    return tuple(min(1.0, x) for x in (lower, middle, upper))


def sorted_midpoints(rows):
    """Exact midpoints of the input binary floats, including adjacent endpoints."""
    return sorted((Fraction(l) + Fraction(r)) / 2 for l, r in rows)


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"L", "R"} <= set(reader.fieldnames):
            raise ValueError("CSV requires L and R columns")
        rows = []
        for line, row in enumerate(reader, 2):
            try:
                rows.append((float(row["L"]), float(row["R"])))
            except (TypeError, ValueError) as error:
                raise ValueError(f"invalid interval on CSV line {line}") from error
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--times", nargs="+", type=float, default=[])
    parser.add_argument("--tol", type=float, default=1e-7)
    parser.add_argument("--max-iter", type=int, default=20000)
    args = parser.parse_args()
    try:
        rows = read_rows(args.csv)
        model = fit(rows, args.tol, args.max_iter)
        midpoints = sorted_midpoints(rows) if args.times else []
        points = []
        for t in args.times:
            lo, rep, hi = cdf(model, t)
            baseline = bisect_right(midpoints, t) / len(rows)
            points.append({"t": t, "lower": lo, "uniform": rep, "upper": hi,
                           "midpoint_ecdf": baseline})
        print(json.dumps({**model, "cdf": points}, indent=2, allow_nan=False))
        return 0 if model["converged"] else 2
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
