"""Calculate finite-sample coverage from the normal population and instrument grid."""
import argparse
import csv
import json
import math
import os
import tempfile
from fractions import Fraction
from pathlib import Path

from study import Grid, METHODS, interval_ranks


def normal_cdf(x, location, scale):
    z = (x - location) / scale
    # Beyond 40 standard deviations the smaller tail rounds to zero in binary64.
    if z < -40:
        return 0.0
    if z > 40:
        return 1.0
    return math.erfc(-float(z) / math.sqrt(2)) / 2


def recorded_probability(t, include_equal, grid, location, scale):
    if not grid.width:
        return normal_cdf(t, location, scale)
    position = t / grid.width - grid.phase
    last = math.floor(position) if include_equal else math.ceil(position) - 1
    return normal_cdf(grid.center(last) + grid.width/2, location, scale)


def binomial_terms(n, count_range, p):
    return math.fsum(math.comb(n, j) * p**j * (1-p)**(n-j) for j in count_range)


def coverage(n, grid, location, scale, method, target):
    boot, sign = interval_ranks(n)
    lo, hi = boot if method == "percentile" else sign
    pad = grid.width/2 if method == "sign_half_bin" else 0
    # Failure on the left and on the right are disjoint. A point mass exactly
    # at the target contributes to neither tail of a closed interval.
    left_p = recorded_probability(target + pad, True, grid, location, scale)
    right_p = recorded_probability(target - pad, False, grid, location, scale)
    too_high = binomial_terms(n, range(lo), left_p)
    too_low = binomial_terms(n, range(hi, n+1), right_p)
    return max(0.0, min(1.0, 1 - too_high - too_low))


def rows(config):
    loc, sigma = Fraction(config["location"]), Fraction(config["scale"])
    grids = [Grid(Fraction(0), Fraction(0))]
    grids.extend(Grid(w, phase)
                 for w in dict.fromkeys(map(Fraction, config["widths"])) if w
                 for phase in dict.fromkeys(map(Fraction, config["phases"])))
    for n in config["sizes"]:
        for grid in grids:
            for method in METHODS:
                for label, target in (("latent", loc), ("rounded", grid.lower_median(loc))):
                    yield [n, str(grid.width), str(grid.phase), method, label, str(target),
                           format(coverage(n, grid, loc, sigma, method, target), ".15g")]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    opts = parser.parse_args()
    settings = json.loads(opts.config.read_text())
    with tempfile.NamedTemporaryFile(dir=opts.output.parent, mode="w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["n", "width", "phase", "method", "target", "target_value", "population_coverage"])
        writer.writerows(rows(settings))
        stream.flush()
        # Publish complete results, preserving the original exclusive-create contract.
        os.link(stream.name, opts.output)
