"""Independent analytical reference: finite uniform selection, without replacement.

This module uses only Python's standard library. It never invokes the simulator.
"""
import argparse
import csv
import gzip
from collections import defaultdict
from itertools import combinations
from math import comb, sqrt
from pathlib import Path
from statistics import mean, stdev


def expected_frequency(cells, counts, plots, k):
    denominator = comb(cells, plots)
    return sum(comb(n, k) * comb(cells - n, plots - k) / denominator
               for n in counts if 0 <= k <= n and 0 <= plots - k <= cells - n)


def expectations(cells, counts, plots):
    return (len(counts) - expected_frequency(cells, counts, plots, 0),
            expected_frequency(cells, counts, plots, 1),
            expected_frequency(cells, counts, plots, 2))


def exhaustive_check():
    # Species are independently represented by occupied site sets, including an absent one.
    species = [{0, 1, 3}, {1, 2}, {3}, set(), {0, 1, 2, 3}]
    observed = []
    for selection in combinations(range(4), 2):
        frequency = [len(s.intersection(selection)) for s in species]
        observed.append((sum(f > 0 for f in frequency), frequency.count(1), frequency.count(2)))
    brute = list(map(mean, zip(*observed)))
    analytic = expectations(4, list(map(len, species)), 2)
    assert max(abs(x - y) for x, y in zip(analytic, brute)) < 1e-10
    print("Six 2-of-4 subsets, enumerated means", brute, "hypergeometric means", analytic)
    # Fixed rows 0,8,16,24 are all even on alternating A/B habitat.
    regular = {(y % 2) for y in range(0, 32, 8) for x in range(0, 32, 8)}
    exact = 2 - 2 * (0.5**16)
    print(f"Alternating single-row habitats: fixed lattice observes {len(regular)}/2 species; "
          f"expected randomized stratified richness {exact:.8f}/2")


def verify_raw(raw, output):
    # Recover true margins from archived occupancy vectors.
    with (Path(__file__).parent / "examples/margins.csv").open() as f:
        margins = defaultdict(list)
        for row in csv.DictReader(f):
            for margin in ("homogeneous", "heavy"):
                margins[margin].append(int(row[margin]))
    groups = defaultdict(lambda: defaultdict(list))
    with gzip.open(raw, "rt", newline="") as f:
        for row in csv.DictReader(f):
            if row["design"] != "uniform":
                continue
            key = row["boundary"], row["pattern"], row["margin"], int(row["plots"])
            groups[key][row["map_id"]].append([int(row[s]) for s in ("observed", "q1", "q2")])
    records = []
    for (boundary, pattern, margin, plots), maps in sorted(groups.items()):
        expected = expectations(1024, margins[margin], plots)
        by_map = [list(map(mean, zip(*values))) for values in maps.values()]
        for kind, target, values in zip(("observed", "q1", "q2"), expected, zip(*by_map)):
            measured = mean(values)
            records.append(dict(boundary=boundary, pattern=pattern, margin=margin, plots=plots,
                                metric=kind, exact=target, measured=measured,
                                residual=measured-target,
                                map_se=stdev(values) / sqrt(len(values)) if len(values) > 1 else ""))
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    worst = max(records, key=lambda r: abs(r["residual"]))
    print("Uniform Monte Carlo vs exact finite-population oracle:", len(records),
          "comparisons, largest absolute residual:", worst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("evidence/surveys.csv.gz"))
    parser.add_argument("--output", type=Path, default=Path("evidence/oracle.csv"))
    args = parser.parse_args()
    exhaustive_check()
    verify_raw(args.raw, args.output)
