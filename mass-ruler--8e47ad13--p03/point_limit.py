"""Exact finite-sample W1 ranking probabilities for a one-bin reference peak."""
import csv
from fractions import Fraction
from itertools import product
from math import comb
import sys


def rank_probabilities(n, shift, distance, contaminant):
    # With a point reference all the sample randomness is K, the number of distant observations.
    # Compare K * distance / n to shift without dividing or rounding.
    counts = {"S": 0, "tie": 0, "C": 0}
    a, b = contaminant.as_integer_ratio()
    for k in range(n + 1):
        margin = k * distance - n * shift
        key = "S" if margin > 0 else "C" if margin < 0 else "tie"
        counts[key] += comb(n, k) * a**k * (b-a)**(n-k)
    denominator = b**n
    assert sum(counts.values()) == denominator
    return {key: Fraction(count, denominator) for key, count in counts.items()}


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["n", "shift", "distance", "contamination", "p_shift", "p_tie", "p_contamination"])
    for n, e in product([15, 16, 17, 64, 512], [Fraction(15, 256), Fraction(1, 16), Fraction(17, 256)]):
        result = rank_probabilities(n, 1, 16, e)
        writer.writerow([n, 1, 16, e, *(f"{float(result[key]):.10f}" for key in ("S", "tie", "C"))])
