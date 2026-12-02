"""Endpoint timestamp corruption stress test, separate from preregistered queue scenarios."""
import csv
import sys

from model import OFFSET, trace
from sieve import estimate


def rows():
    for seed in range(1000, 1032):
        clean = trace(seed, 0, "rising")
        for label, index in (("control", None), ("first", 0), ("last", -1)):
            pairs = clean.copy()
            if index is not None:
                sent, _ = pairs[index]
                pairs[index] = sent, sent + OFFSET + 1_000_000
            e = estimate(pairs)
            yield [seed, label, e["ols_ppm"], e["anchor_ppm"], e["lp_ppm"]]


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["seed", "early_packet", "ols_ppm", "anchor_ppm", "lp_ppm"])
    out.writerows(rows())
