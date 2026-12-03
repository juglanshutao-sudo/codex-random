"""Exact-rational check of an aligned square pulse and first dry step."""
import csv
import sys
from fractions import Fraction as F


def run(stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["ratio", "wet_end", "dry_end", "dry_mean", "two_step_residual"])
    for label in ("0.25", "1", "1.99", "2", "2.01", "4"):
        x = F(label)
        wet = 2 * x / (2 + x)
        dry = wet * (2 - x) / (2 + x)
        mean = (wet + dry) / 2
        residual = x - x * (wet / 2 + mean) - dry
        assert residual == 0 and (dry > 0) == (x < 2) and (dry < 0) == (x > 2)
        writer.writerow([label, wet, dry, mean, residual])


if __name__ == "__main__":
    run(sys.stdout)
