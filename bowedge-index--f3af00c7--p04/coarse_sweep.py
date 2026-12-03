"""Exploratory numerical audit outside the registered detector grid."""
import argparse
import csv
from itertools import product
from pathlib import Path

from optics import Acquisition, observe, reduction
from oracle import audit_peak


def rows():
    widths = [(0.025, 1.), (0.075, 0.5), (0.15, 1.), (0.3, 1.), (0.8, 0.25)]
    for n, (sigma, pixel), phase in product(
        (1.2, 1.3333333333, 1.41), widths, (0., 0.125, 0.25, 0.5, 0.66, 0.75, 0.9)
    ):
        a = Acquisition(n, sigma, pixel, 17, phase)
        r = reduction(a, *observe(a))
        oracle = audit_peak(n, sigma, pixel, phase)
        yield dict(**r, oracle_deg=oracle, peak_difference_deg=r['peak_deg'] - oracle,
                   error_ratio=r['corrected_abs'] / r['baseline_abs'])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    values = list(rows())
    with args.output.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)
    print("cases", len(values), "maximum angular disagreement (deg)",
          max(abs(r["peak_difference_deg"]) for r in values))
    print("cases exceeding half-error ratio", sum(r["error_ratio"] > 0.5 for r in values))
    print("cases with no improvement", sum(r["error_ratio"] >= 1 for r in values))
