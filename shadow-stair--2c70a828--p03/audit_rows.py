#!/usr/bin/env python3
"""Recheck the retained registered-grid CSV using candidate face supports."""
import argparse
import csv
import gzip
import json
from collections import Counter
from itertools import groupby
from math import comb
from pathlib import Path

from support_distance import SupportSearch


def audit(path):
    expected = {(5, k, m) for k in (2, 3) for m in range(11)}
    expected.update((6, 2, m) for m in range(16))
    expected.update((6, 3, m) for m in range(1, 5))
    histogram = Counter()
    checked = Counter()
    with gzip.open(path, "rt", encoding="utf8", newline="") as stream:
        def layer_key(row):
            return tuple(int(row[field]) for field in ("n", "k", "m"))
        for key, records in groupby(csv.DictReader(stream), key=layer_key):
            if key not in expected:
                raise ValueError(f"unexpected or repeated layer {key}")
            expected.remove(key)
            n, k, m = key
            search = SupportSearch(n, k, m)
            seen = set()
            for row in records:
                mask = int(row["family_mask"])
                if mask < 0 or mask.bit_length() > len(search.members) or mask.bit_count() != m or mask in seen:
                    raise ValueError(f"invalid or duplicate family mask {mask} in {key}")
                seen.add(mask)
                size = search.shadow(mask).bit_count()
                excess = size - search.minimum
                distance = search.distance(mask)
                if (size, excess, distance, distance) != tuple(int(row[field]) for field in
                       ("shadow_size", "excess", "bfs_distance", "intersection_distance")):
                    raise ValueError(f"distance or shadow mismatch for {key} mask {mask}")
                if excess == 1:
                    histogram[distance] += 1
            if len(seen) != comb(len(search.members), m):
                raise ValueError(f"incomplete layer {key}")
            checked[key] = len(seen)
    if expected:
        raise ValueError(f"missing registered layers: {sorted(expected)}")
    return {"verified_layers": len(checked), "verified_families": sum(checked.values()),
            "excess_one_distance_counts": dict(sorted(histogram.items()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_csv_gz", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.raw_csv_gz), indent=2))
    except (KeyError, ValueError, OSError, EOFError) as error:
        parser.exit(2, f"audit_rows: {error}\n")
