"""Summarize Monte Carlo variability across independently seeded batches."""
import argparse
import csv
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

from renewal import LAWS, exact


def summarize(seed_csv, out_csv):
    groups = defaultdict(list)
    with Path(seed_csv).open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src):
            groups[(row["law"], int(row["window"]))].append(row)
    laws = {law.name: law for law in LAWS}
    with Path(out_csv).open("w", encoding="utf-8", newline="") as dest:
        fields = ("law", "window", "seed_batches", "recorded_mean", "recorded_mean_se", "shortfall_se_pp")
        writer = csv.DictWriter(dest, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for (name, window), rows in groups.items():
            if len(rows) < 2 or len({r["n"] for r in rows}) != 1 or len({r["seed"] for r in rows}) != len(rows):
                raise ValueError("require distinct seeds and at least two equal-size batches per cell")
            means = [float(r["recorded_wait"]) for r in rows]
            se = stdev(means) / sqrt(len(means))
            full = float(exact(laws[name], window)["full_wait"])
            writer.writerow(dict(law=name, window=window, seed_batches=len(means), recorded_mean=mean(means),
                                 recorded_mean_se=se, shortfall_se_pp=100 * se / full))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed_csv", type=Path)
    parser.add_argument("out_csv", type=Path)
    args = parser.parse_args()
    summarize(args.seed_csv, args.out_csv)
