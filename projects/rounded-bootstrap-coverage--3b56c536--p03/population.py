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


def threshold(t, include_equal, grid):
    if not grid.width:
        return t
    position = t / grid.width - grid.phase
    last = math.floor(position) if include_equal else math.ceil(position) - 1
    return grid.center(last) + grid.width / 2


def coverage(n, grid, location, scale, method, target):
    boot, sign = interval_ranks(n)
    lo, hi = boot if method == "percentile" else sign
    pad = grid.width/2 if method == "sign_half_bin" else 0
    lower = threshold(target-pad, False, grid)
    upper = threshold(target+pad, True, grid)
    below = normal_cdf(lower, location, scale)
    above = normal_cdf(-upper, -location, scale)
    if lower >= location:
        middle = normal_cdf(-lower, -location, scale) - above
    elif upper <= location:
        middle = normal_cdf(upper, location, scale) - below
    else:
        # erf is accurate near the origin where subtracting two CDFs loses digits.
        z1 = float(max(-40, (lower-location)/scale)) / math.sqrt(2)
        z2 = float(min(40, (upper-location)/scale)) / math.sqrt(2)
        middle = (math.erf(z2) - math.erf(z1)) / 2
    # The closed interval covers the target when fewer than hi observations
    # lie strictly below its lower threshold and at most n-lo lie above.
    # Sum nonnegative multinomial masses to retain very small probabilities.
    def powers(prob):
        return [0.0] + [k*math.log(prob) if prob else -math.inf for k in range(1,n+1)]
    a, mid, c = (powers(prob) for prob in (below, middle, above))
    logfactorial = [math.lgamma(k+1) for k in range(n+1)]
    terms = (math.exp(logfactorial[n]-logfactorial[i]-logfactorial[j]-logfactorial[n-i-j]+
                      a[i]+c[j]+mid[n-i-j])
             for i in range(hi) for j in range(min(n-i,n-lo)+1))
    return min(1.0, math.fsum(terms))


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
