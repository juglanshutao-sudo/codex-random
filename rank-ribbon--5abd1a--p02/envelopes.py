"""Exploratory all-natural-ranks test and equal packed-payload capacity sweep."""
import argparse
import csv
import gzip
from io import TextIOWrapper
from pathlib import Path
from statistics import median

from rankribbon import Medoid, Reservoir
from study import FAMILIES, N, ORDERS, SEEDS, interval, permute, population


def worst_witness(sketch, ordered):
    """Return (loss, target rank, estimate, low, high), first maximizer."""
    if isinstance(sketch, Medoid):
        bins = zip(sketch.values, sketch.weights)
        total_weight = sketch.count
    else:
        values = sorted(sketch.values)
        bins = ((v, 1) for v in values)
        total_weight = len(values)
    n = len(ordered)
    previous_end = 0
    cumulative = 0
    worst = None
    for estimate, weight in bins:
        cumulative += weight
        end = cumulative * n // total_weight
        low, high = interval(ordered, estimate)
        for rank in (previous_end + 1, end):
            loss = max(0, low - rank, rank - high)
            if worst is None or loss > worst[0]:
                worst = (loss, rank, estimate, low, high)
        previous_end = end
    return worst


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    summaries = []
    with (output/"witnesses.csv.gz").open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed, TextIOWrapper(compressed, encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["family", "order", "medoid_capacity", "method", "capacity", "seed", "loss", "target", "estimate", "low", "high"])
        for family in FAMILIES:
            ordered = sorted(population(family))
            for order in ORDERS:
                stream = permute(ordered, order)
                for k in (16, 64, 256):
                    sketch = Medoid(k)
                    for value in stream:
                        sketch.add(value)
                    candidate = worst_witness(sketch, ordered)
                    writer.writerow([family, order, k, "medoid", k, "", *candidate])
                    medians = []
                    for cap in (k, 2*k):
                        losses = []
                        for seed in SEEDS:
                            sample = Reservoir(cap, seed)
                            for value in stream:
                                sample.add(value)
                            witness = worst_witness(sample, ordered)
                            writer.writerow([family, order, k, "reservoir", cap, seed, *witness])
                            losses.append(witness[0])
                        medians.append(median(losses))
                    summaries.append((family, order, k, N, candidate[0], candidate[1], *medians))
    with (output/"cells.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["family","order","medoid_capacity","n","medoid_loss","witness_rank","reservoir_same_slots_median","reservoir_double_slots_median"])
        writer.writerows(summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
