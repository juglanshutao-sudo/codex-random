"""Post-protocol finite-sample checks for the coverage difference and empty waits."""
import argparse
import csv
import math
from pathlib import Path

from study import write_csv


def bounds(load, cycles, repeats, gain, alpha=0.05):
    # Independent pathwise differences belong to [-1,1] even when the
    # two interval estimators on a single trajectory are highly correlated.
    radius = math.sqrt(2 * math.log(2 / alpha) / repeats)
    # Every cycle has at least one arrival. If all are singletons, neither
    # Wald interval covers the positive population mean.
    ceiling = -math.expm1(-cycles * math.log1p(load))
    return max(-1.0, gain-radius), min(1.0, gain+radius), ceiling


def generate(cells):
    for row in cells:
        load, k, repeats = float(row["load"]), int(row["cycles"]), int(row["replicates"])
        gain = float(row["paired_difference"])
        lo, hi, ceiling = bounds(load, k, repeats, gain)
        yield dict(load=load, cycles=k, replicates=repeats, difference=gain,
                   reg_only=row["reg_only"], iid_only=row["iid_only"],
                   hoeffding_lo=lo, hoeffding_hi=hi, singletons_coverage_ceiling=ceiling)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cells", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with args.cells.open(newline="") as f:
        write_csv(args.output, list(generate(csv.DictReader(f))))
