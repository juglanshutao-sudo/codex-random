"""Compare the recorded conditional standard errors with finite AR(1) expectations."""
import argparse
from collections import defaultdict
import csv
import gzip
import math
from pathlib import Path
import sys

import numpy as np

from block_season import oracle_se


def expected_se_squared(n, rho, length, method):
    """E[var*(sample mean)] from the exact finite AR(1) covariance matrix."""
    stride = 1 if method == "moving" else length
    starts = list(range(0, n-length+1, stride))
    weights = np.zeros(n)
    for start in starts:
        weights[start:start+length] += 1
    weights /= length * len(starts)
    # Variance of the pool center accounts for the smaller weights near both edges.
    center_variance = weights @ weights + 2*math.fsum(
        rho**lag * float(weights[:-lag] @ weights[lag:]) for lag in range(1, n))
    pool_variance = oracle_se(length, rho)**2
    return max(0., (pool_variance - center_variance)/(n//length))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path, help="trials.csv.gz written by experiment.py")
    args = parser.parse_args()
    samples = defaultdict(list)
    with gzip.open(args.raw, mode="rt", newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            if row["method"] == "oracle":
                continue
            key = int(row["n"]), float(row["rho"]), int(row["length"]), row["method"]
            samples[key].append(float(row["conditional_se"])**2)
    writer = csv.writer(sys.stdout)
    writer.writerow(["n","rho","length","method","samples","expected_rms_ratio","measured_rms_ratio"])
    for (n,rho,length,method), values in sorted(samples.items()):
        reference = oracle_se(n,rho)
        expected = math.sqrt(expected_se_squared(n,rho,length,method))/reference
        measured = math.sqrt(math.fsum(values)/len(values))/reference
        writer.writerow([n,rho,length,method,len(values),expected,measured])


if __name__ == "__main__":
    main()
