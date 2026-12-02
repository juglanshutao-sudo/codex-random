"""Compare all reported boundary probes against exact rational inverse CDFs."""
import csv
from fractions import Fraction
from itertools import accumulate
import sys

import numpy as np

from resampling import METHODS, ancestor_indices


def rational_reference(weights, uniforms, method):
    n = len(weights)
    total = sum(map(Fraction, weights))
    ends = list(accumulate(Fraction(w) / total for w in weights))
    if method == "multinomial":
        points = sorted(map(Fraction, uniforms))
    else:
        offsets = [uniforms[0]] * n if method == "systematic" else uniforms
        points = [(i + Fraction(u)) / n for i, u in enumerate(offsets)]
    from bisect import bisect_right
    return np.array([bisect_right(ends, p) for p in points])


def probes():
    for n in (4, 16, 64, 256):
        cool = np.tile([19., 23.], n // 2)
        for order, x in (("alternating", cool), ("sorted", np.sort(cool)), ("uniform", cool)):
            w = np.ones(n) if order == "uniform" else np.where(x == 19., 0.5, 1.5) / n
            offsets = [0., 0.5 - 2.**-53, np.nextafter(0.5, 0.), 0.5, np.nextafter(0.5, 1.), np.nextafter(1., 0.)]
            for value in offsets:
                for method in ("stratified", "systematic"):
                    u = np.full(n, value)
                    actual = ancestor_indices(w, u, method)
                    exact = rational_reference(w, u, method)
                    yield (n, order, method, value.hex(), int(np.sum(actual != exact)),
                           np.mean(x[actual]), np.mean(x[exact]))


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("n","order","method","uniform_hex","mismatched_indices","observed_C","rational_C"))
    writer.writerows(probes())
