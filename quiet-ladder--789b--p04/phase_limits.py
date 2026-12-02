"""Separate sampling-clock phase sensitivity from continuous-phase quantizer error."""
import argparse
import math
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

from experiment import METHODS, decode, encode, expand, write_csv


def short_period(db, phases=32):
    """1000 Hz sampled at 8000 Hz has eight distinct phases per period."""
    amplitude = 10 ** (db / 20)
    for step in range(phases):
        theta = 2 * np.pi * (np.arange(8) + step / phases) / 8
        samples = amplitude * np.sin(theta)
        for method in METHODS:
            squared = (samples - decode(encode(samples, method), method)) ** 2
            yield dict(dbfs=db, phase_fraction=step / phases, method=method,
                       sqnr_db=10 * np.log10(np.mean(samples ** 2) / np.mean(squared)))


def phase_integral(db, method, rule):
    """Integrate error on each positive quarter-cycle decision interval.

    Symmetry covers the other quadrants. Boundaries in the compressed domain
    are the midpoints between code centres. Include saturation in the last bin.
    """
    amplitude = 10 ** (db / 20)
    cuts = np.arange(1, 128) / 127.5
    if method == "mulaw":
        cuts = expand(cuts)
    theta = np.arcsin(np.r_[0, cuts[cuts < amplitude] / amplitude, 1])
    radius = np.diff(theta)[:, None] / 2
    center = ((theta[1:] + theta[:-1]) / 2)[:, None]
    nodes, weights = rule
    level = decode(encode(amplitude * np.sin(center), method), method)
    errors = amplitude * np.sin(center + nodes * radius) - level
    mse = 2 / math.pi * np.sum(radius * (errors ** 2) * weights)
    return 10 * math.log10(amplitude ** 2 / (2 * mse))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sampled = list(short_period(-12))
    write_csv(args.out / "short-period.csv", sampled)
    rule = leggauss(12)
    check = leggauss(24)
    curve = []
    # Include all V1 integer levels and a fine grid around the coarse reversal.
    for hundredths in sorted(set(range(-7200, 601, 100)) | set(range(-1400, -1099))):
        db = hundredths / 100
        estimates = [phase_integral(db, method, rule) for method in METHODS]
        for value, method in zip(estimates, METHODS):
            if abs(value - phase_integral(db, method, check)) > 1e-9:
                raise ArithmeticError("quadrature convergence check failed")
        curve.append(dict(dbfs=db, linear=estimates[0], mulaw=estimates[1],
                          delta=estimates[1] - estimates[0]))
    write_csv(args.out / "continuous-phase.csv", curve)
    zoom = [r for r in curve if -14 <= r["dbfs"] <= -11]
    crossings = [(a["dbfs"], b["dbfs"]) for a, b in zip(zoom, zoom[1:])
                 if (a["delta"] > 0) != (b["delta"] > 0)]
    for method in METHODS:
        values = [r["sqnr_db"] for r in sampled if r["method"] == method]
        print(f"{method} at -12 dBFS, 8 samples: {min(values):.4f} to {max(values):.4f} dB")
    print("Continuous-phase sign-change brackets on 0.01 dB grid:", crossings)


if __name__ == "__main__":
    main()
