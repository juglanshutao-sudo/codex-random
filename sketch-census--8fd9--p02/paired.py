"""Paired resampling of per-seed errors at the frozen transition checkpoints."""
import argparse
import csv
import gzip
import math
import random
import statistics
import sys
from pathlib import Path


def compare(rows, n, repeats=20000):
    selected = sorted((r for r in rows if int(r["n"]) == n and int(r["width"]) == 64),
                      key=lambda r: int(r["seed"]))
    if [int(r["seed"]) for r in selected] != list(range(64)):
        raise ValueError(f"expected one observation per seed 0..63 at n={n}")
    errors = [(abs(float(r["raw"])/n-1), abs(float(r["small"])/n-1)) for r in selected]
    squares = [(a*a, b*b) for a, b in errors]

    def difference(sample):
        a, b = zip(*sample)
        return 100 * (math.sqrt(statistics.fmean(b)) - math.sqrt(statistics.fmean(a)))

    rng = random.Random(710)
    resampled = sorted(difference(rng.choices(squares, k=len(squares))) for _ in range(repeats))
    return dict(width=64, n=n, seeds=len(selected), bootstrap_replicates=repeats,
                linear=sum(r["branch"] == "linear" for r in selected),
                improved=sum(b<a for a,b in errors), tied=sum(b==a for a,b in errors),
                worsened=sum(b>a for a,b in errors), difference_pp=difference(squares),
                lower_pp=resampled[repeats//40-1], upper_pp=resampled[39*repeats//40-1])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("trials", type=Path)
    args = cli.parse_args()
    with gzip.open(args.trials, "rt", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    results = [compare(rows, n) for n in (128, 160, 192)]
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
