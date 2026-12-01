"""Resolve Hamilton loss counts by total population and a single house transition."""
import argparse
import json
from math import gcd

from seat import hamilton, loses, populations, skew


def slice_counts(total, house, groups):
    counts = {band: dict(pairs=0, eligible=0, losses=0) for band in ("low", "middle", "high")}
    for k in sorted(set(groups)):
        for pop in populations(total, k):
            if gcd(*pop) != 1:
                continue
            row = counts[skew(pop)]
            row["pairs"] += 1
            a, b = hamilton(pop, house), hamilton(pop, house + 1)
            if len(a) == len(b) == 1:
                row["eligible"] += 1
                row["losses"] += loses(a[0], b[0])
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--total", type=int, default=13)
    p.add_argument("--house", type=int, default=6)
    p.add_argument("--groups", type=int, nargs="+", default=[3, 4])
    a = p.parse_args()
    if min(a.groups) < 2 or a.total < max(a.groups) or a.house < 1:
        p.error("Require positive house and group counts in [2, total].")
    print(json.dumps(slice_counts(a.total, a.house, a.groups), indent=2))
