"""Stress-test finite-precision drift rejection with shared binary64 noise.

Exact rational differences isolate estimator cancellation from input quantization.
"""
import csv
from fractions import Fraction as Q
import sys

import numpy as np

from drift_null import FACTORS, estimates


def hadamard(seq, m):
    sums = [Q(0)]
    for sample in seq:
        sums.append(sums[-1] + sample)
    d = [sums[i+3*m]-3*sums[i+2*m]+3*sums[i+m]-sums[i]
         for i in range(len(seq)-3*m+1)]
    return sum(x*x for x in d) / (6*m*m*len(d))


def run(output):
    n, sigma = 192, 1e-14
    noise = np.random.default_rng(44).normal(0, sigma, n)
    t = 2*np.arange(n)-(n-1)
    exact_noise = list(map(Q.from_float, noise.tolist()))
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["slope_per_s","m","exact_change_over_floor","rounded_input_change_over_floor",
                     "estimator_error_over_floor"])
    for slope in (1e-14,1e-12,1e-10,1e-8):
        ideal = [e + Q.from_float(slope)*int(i) for i,e in zip(t,exact_noise)]
        measured = noise + slope*t
        rounded = list(map(Q.from_float, measured.tolist()))
        for m in FACTORS:
            base = hadamard(exact_noise,m)
            exact = hadamard(ideal,m)
            actual = hadamard(rounded,m)
            numerical = estimates(measured,m)["ohvar"]
            floor = sigma**2/m
            writer.writerow([slope,m,float(exact-base)/floor,float(actual-base)/floor,
                             float((numerical-np.longdouble(float(actual)))/floor)])


if __name__ == "__main__":
    run(sys.stdout)
