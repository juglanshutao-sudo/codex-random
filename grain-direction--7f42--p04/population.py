#!/usr/bin/env python3
"""Phase-averaged jitter variance and angular integration, independent of trial data."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

from core import validate


def one_minus_sinc_squared(cycles):
    z = math.pi * cycles
    if abs(z) < 0.01:
        t = z * z
        return t * (1/3 + t * (-2/45 + t / 315))
    return 1 - (math.sin(z) / z) ** 2


def mse_at(angle, frequency, harmonics, nx, ny, samples):
    total = 0.0
    for h, amplitude in harmonics:
        a = one_minus_sinc_squared(frequency * h * math.cos(angle) / nx)
        b = one_minus_sinc_squared(frequency * h * math.sin(angle) / ny)
        total += amplitude**2 * (a + b - a*b) / (2*samples)
    return total


def average(width, frequency, harmonics, nx, ny, budget):
    end = math.radians(width)
    def evaluate(quantile):
        return mse_at(quantile * end, frequency, harmonics, nx, ny, budget)
    # Even integrand. Parameterizing by a uniform quantile also handles w = 0.
    return quad(evaluate, 0, 1, epsabs=1e-14, epsrel=1e-11, limit=250)[0]


def analyze(config, dest):
    validate(config)
    dest.mkdir(parents=True, exist_ok=True)
    rows, roots = [], []
    for split in ("design", "holdout"):
        frequencies, harmonics = config[split+"_frequencies"], config[split+"_harmonics"]
        for n in config["budgets"]:
            side = math.isqrt(n)
            if side*side != n or side % 2:
                raise ValueError("budget requires a square with even side length")
            grids = [(1,1), (side,side), (2*side,side//2)]
            def comparison(width):
                return np.mean([average(width, f, harmonics, *grids[2], n) -
                                average(width, f, harmonics, *grids[1], n) for f in frequencies])
            for width in config["widths_deg"]:
                observed = []
                for f in frequencies:
                    theory = [average(width, f, harmonics, *g, n) for g in grids]
                    observed.append(theory)
                    rows.append([split, n, width, f, *theory, theory[2] - theory[1]])
                means = np.mean(observed, axis=0)
                rows.append([split, n, width, "all", *means, means[2] - means[1]])
            widths = config["widths_deg"]
            for left, right in zip(widths, widths[1:]):
                if comparison(left) * comparison(right) < 0:
                    root = brentq(comparison, left, right, xtol=1e-9)
                    roots.append(dict(split=split, budget=n, left_deg=left, right_deg=right,
                                      population_crossing_deg=root))
    with (dest / "population.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["split", "budget", "width_deg", "frequency", "uniform_mse", "square_mse",
                         "rectangle_mse", "delta_mse"])
        writer.writerows(rows)
    (dest / "population-crossings.json").write_text(json.dumps(roots, indent=2) + "\n")
    print(json.dumps(roots, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=Path(__file__).with_name("protocol.json"))
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    try:
        analyze(json.loads(options.protocol.read_text()), options.out)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
