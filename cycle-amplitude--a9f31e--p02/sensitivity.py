"""Post-registration diagnostic: shift grid origin on the archived input traces."""
import argparse
import csv
import gzip
from collections import defaultdict
from decimal import Decimal as D
from itertools import groupby
from pathlib import Path
from statistics import median

from rainflow_core import extract, measured, proxy


def sweep(path):
    with gzip.open(path, "rt", newline="") as raw:
        rows = csv.DictReader(raw)
        for (case, seed), history in groupby(rows, lambda row: (row["case"], row["seed"])):
            values = [D(row["stress_mpa"]) for row in history]
            events = list(extract(values))
            reference = proxy(events, 5)
            reference_count = sum(c.count for c in events)
            for origin in map(D, ("0", "1.25", "2.5", "3.75")):
                events = list(extract(measured(values, D(5), origin)))
                total = sum(c.count for c in events)
                yield (case, seed, origin, total / reference_count, proxy(events, 5) / reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("histories", type=Path)
    parser.add_argument("csv", type=Path, help="new CSV output path")
    args = parser.parse_args()
    data = list(sweep(args.histories))
    with args.csv.open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("case", "seed", "origin_mpa", "count_ratio", "proxy_ratio"))
        writer.writerows(data)
    groups = defaultdict(list)
    for case, seed, origin, count, ratio in data:
        groups[(case, origin)].append(ratio)
    for (case, origin), ratios in groups.items():
        print(f"{case:10} origin={origin:>4} median={median(ratios):.4f}  "
              f"under 0.99: {sum(r < .99 for r in ratios):2}  over 1.01: {sum(r > 1.01 for r in ratios):2}")


if __name__ == "__main__":
    main()
