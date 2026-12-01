"""Reproduce the frozen RankRibbon confirmation experiment."""
import argparse
from bisect import bisect_left, bisect_right
import csv
import gzip
from io import TextIOWrapper
import json
from pathlib import Path
import random
from statistics import median

from rankribbon import DEFAULT_PERCENTS, Medoid, Reservoir, target

FAMILIES = ("grid", "steps", "atom", "lobes")
ORDERS = ("ascending", "descending", "extremes", "shuffle")
N = 2048
CAPACITY = 64
SEEDS = range(31)


def population(family, n=N):
    if family == "grid":
        return list(range(n))
    if family == "steps":
        return [i % 17 for i in range(n)]
    if family == "atom":
        cut = 9*n // 10
        return [0] * cut + list(range(1, n-cut+1))
    if family == "lobes":
        cut = 3*n // 4
        return list(range(cut)) + [10000 + i*32 for i in range(n-cut)]
    raise ValueError(f"unknown family {family}")


def permute(values, order):
    ordered = sorted(values)
    if order == "ascending":
        return ordered
    if order == "descending":
        return ordered[::-1]
    if order == "extremes":
        return [ordered[i//2 if i % 2 == 0 else -(1 + i//2)] for i in range(len(ordered))]
    if order == "shuffle":
        random.Random(314159).shuffle(ordered)
        return ordered
    raise ValueError(f"unknown order {order}")


def interval(ordered, estimate):
    low = bisect_left(ordered, estimate) + 1
    high = bisect_right(ordered, estimate)
    if low > high:
        raise ValueError("estimate is absent from the population")
    return low, high


def measure(sketch, ordered, writer, identifiers):
    errors = []
    for percent in DEFAULT_PERCENTS:
        rank = target(len(ordered), percent)
        estimate = sketch.quantile(percent)
        low, high = interval(ordered, estimate)
        error = max(0, low-rank, rank-high)
        writer.writerow([*identifiers, percent, rank, ordered[rank-1], estimate, low, high, error])
        errors.append(error)
    return max(errors)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    with (output/"queries.csv.gz").open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped, TextIOWrapper(zipped, encoding="utf-8", newline="") as queries:
        writer = csv.writer(queries, lineterminator="\n")
        writer.writerow(["family", "order", "method", "seed", "percent", "target", "exact", "estimate", "low", "high", "loss"])
        for family in FAMILIES:
            ordered = sorted(population(family))
            for order in ORDERS:
                stream = permute(ordered, order)
                losses = []
                for seed in [None, *SEEDS]:
                    sketch = Medoid(CAPACITY) if seed is None else Reservoir(CAPACITY, seed)
                    for value in stream:
                        sketch.add(value)
                    identity = (family, order, "medoid" if seed is None else "reservoir", seed)
                    losses.append(measure(sketch, ordered, writer, identity))
                candidate, sample = losses[0], losses[1:]
                midpoint = median(sample)
                rows.append((family, order, candidate, midpoint, min(sample), max(sample), int(candidate <= midpoint)))
    with (output/"cells.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["family", "order", "medoid", "reservoir_median", "reservoir_min", "reservoir_max", "meets"])
        writer.writerows(rows)
    passed = sum(r[-1] for r in rows)
    report = dict(n=N, capacity=CAPACITY, seed_count=len(SEEDS), query_count=len(rows)*(len(SEEDS)+1)*len(DEFAULT_PERCENTS),
                  cells_meeting_H1=passed, total_cells=len(rows), decision="supported_on_grid" if passed == len(rows) else "refuted")
    (output/"decision.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for raw queries, cells and decision")
    print(json.dumps(run(parser.parse_args().out)))
