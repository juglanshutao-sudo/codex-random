"""A paired study of small full-matrix leaves. Emit or audit observation CSV."""
import argparse
import csv
import gc
from itertools import product
from random import Random
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

from alignment import cost, full, hybrid, replay, seam
from benchmark import WORDS, sample

FAMILIES = ("sparse", "rewrite", "block_insert", "block_delete")
BUDGETS = (0, 64, 256, 1024)
SEEDS = (29, 83)
TRIALS = 5
FIELDS = ("family", "seed", "old_len", "new_len", "budget", "metric", "trial", "value", "cost", "columns")


def case(family, seed):
    if family in ("sparse", "rewrite"):
        return sample(family, 384, seed)
    rng = Random(seed)
    base = rng.choices(WORDS, k=96)
    expanded = base[:48] + rng.choices(WORDS, k=480) + base[48:]
    return (base, expanded) if family == "block_insert" else (expanded, base)


def solve(old, new, budget):
    return hybrid(old, new, budget) if budget else seam(old, new)


def measure(family, seed, writer):
    old, new = case(family, seed)
    optimum = cost(full(old, new))

    def write(path, budget, metric, trial, value):
        observed = cost(path)
        if observed != optimum or replay(old, path) != new:
            raise ValueError((family, seed, budget, "invalid path"))
        writer.writerow((family, seed, len(old), len(new), budget, metric, trial,
                         value, observed, len(path)))

    for budget in BUDGETS:
        solve(old, new, budget)
    for trial in range(TRIALS):
        start = (seed + trial) % len(BUDGETS)
        for budget in BUDGETS[start:] + BUDGETS[:start]:
            gc.collect()
            t0 = perf_counter_ns()
            path = solve(old, new, budget)
            elapsed = perf_counter_ns() - t0
            write(path, budget, "time_ns", trial + 1, elapsed)
            del path
    for budget in BUDGETS:
        gc.collect()
        tracemalloc.start()
        try:
            path = solve(old, new, budget)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        write(path, budget, "peak_bytes", 1, peak)
        del path


def audited_summary(stream):
    expected = set(product(FAMILIES, SEEDS, BUDGETS,
                           [("time_ns", t) for t in range(1, TRIALS + 1)] + [("peak_bytes", 1)]))
    values = {}
    for row in csv.DictReader(stream):
        family, seed, budget = row["family"], int(row["seed"]), int(row["budget"])
        metric, trial, value = row["metric"], int(row["trial"]), int(row["value"])
        key = (family, seed, budget, (metric, trial))
        if key not in expected or value <= 0:
            raise ValueError(f"bad or duplicate trial {row}")
        expected.remove(key)
        values.setdefault((family, seed, budget, metric), []).append(value)
        if trial == 1 and metric == "time_ns":
            old, new = case(family, seed)
            path = solve(old, new, budget)
            if replay(old, path) != new or cost(path) != cost(full(old, new)):
                raise ValueError("reconstruction mismatch")
            metadata = len(old), len(new), cost(path), len(path)
            values[family, seed, budget, "meta"] = metadata
        observed = tuple(int(row[k]) for k in ("old_len", "new_len", "cost", "columns"))
        # Observations may be reordered; compare after all trials have arrived.
        values.setdefault((family, seed, budget, "observed"), set()).add(observed)
    if expected:
        raise ValueError(f"missing {len(expected)} observations")
    print("family,seed,budget,median_ms,peak_bytes,time_ratio_vs_seam,peak_ratio_vs_seam")
    for family, seed, budget in product(FAMILIES, SEEDS, BUDGETS):
        if values[family, seed, budget, "observed"] != {values[family, seed, budget, "meta"]}:
            raise ValueError((family, seed, budget, "archived metadata disagrees"))
        time = median(values[family, seed, budget, "time_ns"])
        peak = values[family, seed, budget, "peak_bytes"][0]
        base_time = median(values[family, seed, 0, "time_ns"])
        base_peak = values[family, seed, 0, "peak_bytes"][0]
        print(f"{family},{seed},{budget},{time/1e6:.4f},{peak},{time/base_time:.4f},{peak/base_peak:.4f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="cmd", required=True)
    actions.add_parser("run")
    summary = actions.add_parser("summary")
    summary.add_argument("csv", type=argparse.FileType("r", encoding="utf-8"))
    args = p.parse_args()
    if args.cmd == "summary":
        audited_summary(args.csv)
    else:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(FIELDS)
        for family, seed in product(FAMILIES, SEEDS):
            measure(family, seed, writer)


if __name__ == "__main__":
    main()
