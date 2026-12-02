"""Post-registration sensitivity of a Wilson coverage audit to grid origin."""
import argparse
import csv
import sys

import numpy as np

from atlas import audit, evaluate, intervals


def phase_grid(bins, phase, phases, low, high):
    """Return an equally spaced shifted lattice plus the two domain endpoints."""
    numerators = np.arange(bins + 1) * phases + phase
    grid = numerators / (bins * phases)
    return np.r_[low, grid[(grid > low) & (grid < high)], high]


def sweep(sizes, resolutions, phases, low, high):
    for n in sizes:
        bounds = intervals(n, .95, "wilson")
        exact = audit(bounds, low, high)["infimum"]
        for bins in resolutions:
            for phase in range(phases):
                grid = phase_grid(bins, phase, phases, low, high)
                coverage, _ = evaluate(bounds, grid)
                i = int(coverage.argmin())
                yield dict(n=n, bins=bins, phase=phase, phases=phases,
                           samples=len(grid), grid_argmin=float(grid[i]),
                           grid_min=float(coverage[i]), infimum=exact,
                           optimism=float(coverage[i] - exact))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[5, 10, 16, 20, 40, 80, 160])
    parser.add_argument("--bins", type=int, nargs="+", default=[100, 1000])
    parser.add_argument("--phases", type=int, default=8)
    args = parser.parse_args()
    if (any(not 1 <= n <= 500 for n in args.sizes)
            or any(not 2 <= b <= 2000 for b in args.bins)
            or not 1 <= args.phases <= 64):
        parser.error("sizes must be 1–500, bins 2–2000 and phases 1–64")
    rows = sweep(args.sizes, args.bins, args.phases, .05, .95)
    first = next(rows)
    writer = csv.DictWriter(sys.stdout, fieldnames=first.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)
