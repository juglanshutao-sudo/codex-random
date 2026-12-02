"""Measure elapsed time for both exact solves on a fixed set of profiles."""
import csv
import platform
import sys
from time import perf_counter
from panel import analyze, simulate


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["python", "machine", "candidates", "ballots", "seed", "both_rules_seconds"])
    for n in (5, 8, 11, 14):
        for seed in range(3):
            profile = simulate(seed, [13, 1, 1, 1], "shared", n)
            start = perf_counter()
            analyze(profile)
            writer.writerow([platform.python_version(), platform.machine(), n, 16, seed, f"{perf_counter() - start:.6f}"])
