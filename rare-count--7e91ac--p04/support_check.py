"""Post-protocol sensitivity by threshold reachability, retaining each profile."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction as F
from decimal import Decimal
from pathlib import Path

from experiment import write_csv


def analyze(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["n"], row["mean"], row["h"]].append(row)
    results = []
    for (n, mean, h), profile in groups.items():
        for method in ("poisson", "normal_cc"):
            for reachable in (True, False):
                subset = [(row, F(row["exact_fraction"])) for row in profile
                          if bool(F(row["exact_fraction"])) == reachable]
                if not subset:
                    continue
                peak = max(subset, key=lambda pair: abs(Decimal(pair[0][method + "_error"])))
                entry = dict(n=n, mean=mean, h=h, method=method, reachable=reachable,
                             thresholds=len(subset), worst_k=peak[0]["k"],
                             max_abs=abs(Decimal(peak[0][method + "_error"])))
                for percent in (1, 5):
                    target = F(percent, 100)
                    entry[f"flips_{percent}pct"] = sum(
                        (truth >= target) != (F(row[method]) >= target) for row, truth in subset)
                results.append(entry)
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("thresholds", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with args.thresholds.open(newline="") as stream:
        write_csv(args.output, analyze(csv.DictReader(stream)))
