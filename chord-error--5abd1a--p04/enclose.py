"""Bracket the directed error over continuous parameter intervals."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from chord import adaptive, bernstein, corpus, diameter, distances, uniform


def derivative(p, t):
    return 3*((1-t)**2*(p[1]-p[0]) + 2*t*(1-t)*(p[2]-p[1]) + t**2*(p[3]-p[2]))


def interval_controls(p, grid):
    """Exact subcurve controls in real arithmetic via endpoint derivatives."""
    values = bernstein(p, grid)
    thirdwidth = np.diff(grid)/3
    tangent = derivative(p, grid)
    return np.array([values[:-1], values[:-1]+thirdwidth*tangent[:-1],
                     values[1:]-thirdwidth*tangent[1:], values[1:]])


def bounds(controls, polygon, scale):
    if scale == 0:
        return 0., 0.
    # At endpoints take min over segments. For each subcurve and segment,
    # convexity bounds every curve point by the farthest control distance.
    near = np.full((2, controls.shape[1]), np.inf)
    cap = np.full(controls.shape[1], np.inf)
    for a, b in zip(polygon, polygon[1:]):
        d = distances(controls, a, b)
        near = np.minimum(near, d[[0, 3]])
        cap = np.minimum(cap, d.max(axis=0))
    return np.max(near)/scale, np.max(cap)/scale


def audit(destination, divisions):
    destination.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0, 1, divisions+1)
    signs = Counter()
    max_gap = 0.
    with (destination/"bounds.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("curve", "segments", "method", "lower", "upper", "gap"))
        for name, p in corpus():
            controls = interval_controls(p, grid)
            for k in (4, 7, 8, 9, 16):
                u_knots, u = uniform(p, k)
                a_knots, a = adaptive(p, k)
                ulim = bounds(controls, u, diameter(p))
                alim = bounds(controls, a, diameter(p))
                for label, (lower, upper) in (("uniform", ulim), ("adaptive", alim)):
                    max_gap = max(max_gap, upper-lower)
                    writer.writerow((name, k, label, lower, upper, upper-lower))
                if k == 8 and name.startswith("random"):
                    if u_knots == a_knots:
                        signs["identical_knots"] += 1
                    elif alim[1] < ulim[0] - 1e-12:
                        signs["adaptive_smaller"] += 1
                    elif ulim[1] < alim[0] - 1e-12:
                        signs["uniform_smaller"] += 1
                    else:
                        signs["overlap"] += 1
    summary = {"intervals": divisions, "trials": 69*5*2,
               "max_normalized_enclosure_gap": max_gap,
               "primary_comparison_counts": dict(signs)}
    (destination/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--intervals", type=int, default=2048)
    args = parser.parse_args()
    if args.intervals < 1:
        parser.error("interval count must be positive")
    print(json.dumps(audit(args.out, args.intervals), indent=2))
