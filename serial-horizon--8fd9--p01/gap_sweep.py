"""Exact endpoint sensitivity to the position of a block of missing labels."""
import argparse
from fractions import Fraction
from math import comb
from pathlib import Path

from experiment import write_rows
from horizon import estimate, upper_bound


def compare_frame(labels, k, endpoint):
    """Weight each attainable maximum by its number of sampling subsets."""
    labels = sorted(labels)
    total = comb(len(labels), k)
    sums = dict.fromkeys(("max_bias", "max_mse", "corrected_bias", "corrected_mse",
                         "coverage", "mean_width"), 0)
    for rank, maximum in enumerate(labels[k-1:], k):
        weight = comb(rank - 1, k - 1)
        corrected_error = estimate(maximum, k) - endpoint
        upper = upper_bound(maximum, k)
        sums["max_bias"] += weight * (maximum - endpoint)
        sums["max_mse"] += weight * (maximum - endpoint)**2
        sums["corrected_bias"] += weight * corrected_error
        sums["corrected_mse"] += weight * corrected_error**2
        sums["coverage"] += weight * (maximum <= endpoint <= upper)
        sums["mean_width"] += weight * (upper - maximum)
    return {name: Fraction(value, total) for name, value in sums.items()}


def sweep():
    for start in range(1, 61):
        # Keep endpoint 100 visible in every 60-card frame.
        labels = list(range(1, start)) + list(range(start + 40, 101))
        yield {"first_missing": start, "last_missing": start + 39, "visible": len(labels),
               "k": 8, "endpoint": 100, **compare_frame(labels, 8, 100)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    write_rows(parser.parse_args().csv, list(sweep()))
