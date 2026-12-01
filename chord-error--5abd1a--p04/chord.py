"""Fixed-output-budget cubic Bézier flattening experiment, Python 3.10+."""
import argparse
import csv
import json
import math
import random
from pathlib import Path
from statistics import median

import numpy as np


def bernstein(p, t):
    """Accept scalar or vector t. Points are represented as x + i*y."""
    u = 1 - t
    return u**3*p[0] + 3*u**2*t*p[1] + 3*u*t**2*p[2] + t**3*p[3]


def distances(z, a, b):
    d = b - a
    if d == 0:
        return np.abs(z - a)
    projected = np.clip(((z - a) * d.conjugate()).real / abs(d)**2, 0, 1)
    return np.abs(z - (a + projected*d))


def split(p):
    a, b, c, d = p
    ab, bc, cd = (a+b)/2, (b+c)/2, (c+d)/2
    abc, bcd = (ab+bc)/2, (bc+cd)/2
    m = (abc+bcd)/2
    return (a, ab, abc, m), (m, bcd, cd, d)


def proxy(p):
    return max(distances(p[1], p[0], p[3]), distances(p[2], p[0], p[3]))


def adaptive(p, budget):
    leaves = [(0., 1., p, proxy(p))]
    while len(leaves) < budget:
        i = max(range(len(leaves)), key=lambda j: leaves[j][3])
        lo, hi, controls, _ = leaves[i]
        mid = (lo+hi)/2
        left, right = split(controls)
        leaves[i:i+1] = [(lo, mid, left, proxy(left)), (mid, hi, right, proxy(right))]
    return [leaf[0] for leaf in leaves] + [1.], [leaf[2][0] for leaf in leaves] + [p[3]]


def uniform(p, budget):
    knots = [i/budget for i in range(budget+1)]
    return knots, [bernstein(p, t) for t in knots]


def diameter(p):
    x, y = [z.real for z in p], [z.imag for z in p]
    return math.hypot(max(x)-min(x), max(y)-min(y))


def score(points, reference, grid, scale):
    errors = np.full(len(grid), np.inf)
    for a, b in zip(points, points[1:]):
        errors = np.minimum(errors, distances(reference, a, b))
    j = int(np.argmax(errors))
    return float(errors[j])/scale if scale else 0., float(grid[j])


def corpus():
    for seed in range(64):
        rng = random.Random(seed)
        yield f"random-{seed:02}", [complex(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(4)]
    yield "line", [0j, 1+1j, 2+2j, 3+3j]
    yield "closed", [0j, 1+3j, -1+3j, 0j]
    yield "cusp", [1-1j, -1/3+1j, -1/3-1j, 1+1j]
    yield "loop", [3/16+0j, -7/48+1j/16, -7/48-5j/24, 3/16+3j/16]
    yield "reversal", [0j, 4+0j, -3+0j, 1+0j]


def ratio(candidate, baseline):
    if baseline <= 1e-12:
        return 1. if candidate <= 1e-12 else math.inf
    return candidate / baseline


def run(dest, samples, budgets=(4, 8, 16)):
    dest.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0., 1., samples)
    examples = dict(corpus())
    data = {name: [[z.real, z.imag] for z in pts] for name, pts in examples.items()}
    (dest/"curves.json").write_text(json.dumps(data, indent=2) + "\n")
    groups = {k: [] for k in budgets}
    with (dest/"trials.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("curve", "segments", "method", "max_distance_normalized", "worst_t", "knots"))
        for name, p in examples.items():
            reference = bernstein(p, grid)
            scale = diameter(p)
            for k in groups:
                errors = []
                for method in (uniform, adaptive):
                    knots, points = method(p, k)
                    error, t = score(points, reference, grid, scale)
                    errors.append(error)
                    if method is uniform:
                        uniform_knots = knots
                    writer.writerow((name, k, method.__name__, error, t, json.dumps(knots)))
                if name.startswith("random-"):
                    u, a = errors
                    groups[k].append((ratio(a, u), u-a, name, knots == uniform_knots))
    summary = {}
    for k, pairs in groups.items():
        losing = [row for row in pairs if row[1] < -1e-12]
        wins = sum(delta > 1e-12 for _, delta, _, _ in pairs)
        worst_loss = max(losing, default=None)
        summary[k] = {
            "median_ratio": median(row[0] for row in pairs),
            "wins": wins, "ties": len(pairs)-wins-len(losing), "losses": len(losing),
            "n": len(pairs), "identical_knots": sum(row[3] for row in pairs),
            "largest_loss_ratio": worst_loss[0] if worst_loss else None,
            "largest_loss_curve": worst_loss[2] if worst_loss else None,
        }
    result = {"samples": samples, "random_curves": summary}
    if samples == 2049 and set(budgets) == {4, 8, 16}:
        primary = summary[8]
        met = int(primary["median_ratio"] <= .85) + int(primary["wins"]/primary["n"] >= .65)
        result["conclusion"] = ["refuted", "partial", "supported_within_design"][met]
    else:
        result["analysis"] = "sensitivity"
    (dest/"summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="directory for CSV and JSON files")
    parser.add_argument("--samples", type=int, default=2049, help="grid points including both endpoints")
    parser.add_argument("--budgets", nargs="+", type=int, default=[4, 8, 16],
                        help="positive segment counts for sensitivity analysis")
    args = parser.parse_args()
    if min(args.budgets) < 1 or len(set(args.budgets)) != len(args.budgets):
        parser.error("budgets must be distinct positive integers")
    if args.samples < 2:
        parser.error("need at least two reference points")
    print(json.dumps(run(args.out, args.samples, args.budgets), indent=2))
