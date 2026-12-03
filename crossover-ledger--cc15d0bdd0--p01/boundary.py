"""Measure Monte Carlo resolution of the two risk crossings using archived paired trials."""
import argparse
import csv
import gzip
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from crossover import Design
from study import csv_rows

OFFSETS = (-.10, -.02, 0., .02, .10)


def paired_errors(archive, n):
    with gzip.open(archive, "rt", encoding="utf8") as file:
        rows = csv.DictReader(file)
        arr = np.array([[float(r[k]) for k in ("AB_1", "AB_2", "BA_1", "BA_2")]
                        for r in rows if int(r["N"]) == n])
    if len(arr) < 2:
        raise ValueError(f"at least two archived trials needed for N={n}")
    a1, b2, b1, a2 = arr.T
    first = b1-a1
    paired = ((b2-a2) + first)/2
    return paired-2., first-2.


def summarize_crossings(paired, first, n):
    """Raw inputs are B-minus-A errors at delta=0, with common random numbers."""
    m = len(paired)
    theo = Design(n//2, n//2).theory()
    k = theo["equal_mse_abs_delta"]
    b = paired.mean()
    c = (paired**2-first**2).mean()
    # Mean squared-error gap at delta is delta²/4 + b*delta + c.
    if b*b <= c:
        raise ValueError("the archived empirical risks have no two distinct real crossings")
    radius = 2*math.sqrt(b*b-c)
    roots = []
    grid = []
    for sign in (-1, 1):
        empirical = -2*b + sign*radius
        residual = (paired+empirical/2)**2 - first**2
        slope = empirical/2+b
        root_se = residual.std(ddof=1) / (math.sqrt(m)*abs(slope))
        z = NormalDist().inv_cdf(.975)
        roots.append(dict(n=n, repetitions=m, sign=sign, theoretical_root=sign*k,
                          empirical_root=empirical, root_mcse=root_se,
                          normal95_low=empirical-z*root_se, normal95_high=empirical+z*root_se))
        for off in OFFSETS:
            delta = sign*k + off
            gap = (paired+delta/2)**2 - first**2
            g = gap.mean()
            se = gap.std(ddof=1)/math.sqrt(m)
            low, high = g-4*se, g+4*se
            label = "unresolved"
            if high < 0:
                label = "paired lower MSE"
            elif low > 0:
                label = "first lower MSE"
            grid.append(dict(n=n, side=sign, offset=off, delta=delta,
                             theoretical_mse_gap=(delta**2-k**2)/4,
                             paired_emp_mse_gap=g, mcse=se, low_4se=low, high_4se=high,
                             resolution=label))
    return roots, grid


def run(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    roots, grid = [], []
    for n in (24, 96, 384):
        a, b = summarize_crossings(*paired_errors(archive, n), n)
        roots.extend(a)
        grid.extend(b)
    csv_rows(output/"risk-crossings.csv", roots)
    csv_rows(output/"near-crossing.csv", grid)
    print(f"{len(roots)} empirical roots, {len(grid)} paired-MCSE comparisons")
    for r in grid:
        if r["n"]==96 and r["side"]==1:
            print(f'{r["delta"]:+.6f}  gap {r["paired_emp_mse_gap"]:+.6f}'
                  f'  four-SE interval [{r["low_4se"]:+.6f}, {r["high_4se"]:+.6f}]'
                  f'  {r["resolution"]}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("results/period-means.csv.gz"))
    parser.add_argument("--output", type=Path, default=Path("diagnostics"))
    args = parser.parse_args()
    run(args.archive, args.output)
