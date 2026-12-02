"""Independent invariants and exact enumeration for the allocation and design formulas."""
import csv
import gzip
import itertools
import json
import math
import statistics
import sys
from pathlib import Path
from strata_draw import allocate, strat_variance


def check_model():
    sizes = (4, 5, 6)
    sd = (0, 0.4, 2.1)
    for budget in range(3, 16):
        actual = tuple(allocate(sizes, sd, budget))
        def criterion(ns):
            return sum((s * d) ** 2 / n for s, d, n in zip(sizes, sd, ns))
        feasible = [a for a in itertools.product(*(range(1, s+1) for s in sizes)) if sum(a) == budget]
        assert math.isclose(criterion(actual), min(map(criterion, feasible)))
    groups = [[-1, 1, 2], [3, 9, 10, 11]]
    counts = [2, 1]
    means = [sum(len(g) * statistics.mean(x) for g, x in zip(groups, draw)) / 7
             for draw in itertools.product(*(itertools.combinations(g, n) for g, n in zip(groups, counts)))]
    assert math.isclose(statistics.pvariance(means), strat_variance(groups, counts))
    print("PASS 13 exhaustive integer allocation budgets; exact FPC variance from 12 possible samples")


def check_data(out):
    meta = json.loads((out / "run.json").read_text())
    with (out / "census.csv").open() as f:
        census = list(csv.DictReader(f))
    assert len(census) == 1200 and sum(int(r["rare"]) for r in census) == 6
    for labels in ("clean", "shuffled"):
        assert [sum(int(r[labels]) == h for r in census) for h in range(4)] == [480, 360, 240, 120]
    truth = {k: statistics.fmean(float(r[k]) for r in census) for k in ("location", "dispersion", "rare")}
    counts, misses = {}, {}
    with gzip.open(out / "draws.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            key = r["outcome"], r["labels"], int(r["budget"]), r["method"]
            counts[key] = counts.get(key, 0) + 1
            assert int(r["rep"]) == counts[key] - 1
            ns = list(map(int, r["main_alloc"].split("/")))
            assert all(n > 0 for n in ns) and sum(ns) + int(r["pilot_n"]) == key[2]
            assert float(r["truth"]) == truth[key[0]]
            if key[3] == "pilot":
                assert int(r["pilot_n"]) == 16
            if key[0] == "rare" and key[3] == "pilot":
                misses[key] = misses.get(key, 0) + (int(r["pilot_events"]) == 0)
    assert len(counts) == 48 and set(counts.values()) == {meta["reps_per_cell_and_method"]}
    with (out / "summary.csv").open() as f:
        summary = list(csv.DictReader(f))
    assert len(summary) == 48
    for r in summary:
        key = r["outcome"], r["labels"], int(r["budget"]), r["method"]
        if key in misses:
            assert math.isclose(float(r["pilot_miss_rate"]), misses[key]/counts[key])
    print(f"PASS {sum(counts.values())} records; 48 cells; census truth, draw cost, replication IDs and pilot misses")


if __name__ == "__main__":
    check_model()
    check_data(Path(sys.argv[1]))
