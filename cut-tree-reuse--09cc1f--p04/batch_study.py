"""Held-out query batches: compare bounded fallback, caching, and full rebuild."""
import argparse
import csv
from itertools import product
from pathlib import Path
from random import Random

from cuts import audit, capacity, change, run, separates, snapshot
from workloads import FAMILIES, REGIMES, batches, instance, scenarios

METHODS = ("all", "memo", "adaptive", "rebuild", "direct")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("at least one timing per cell is required")
    cases = list(product((9, 16, 36, 64), FAMILIES, REGIMES, (83,)))
    cases += list(product((16,), FAMILIES, REGIMES, (137,)))
    count = 0
    writer = None
    warm, _ = instance(9, "grid", "tie", 0)
    for method in METHODS:
        run(warm, (0, 1, 3), [(0, 8)], method)
    with args.output.open("w", newline="") as f:
        for n, family, regime, seed in cases:
            graph, labels = instance(n, family, regime, seed)
            old = [snapshot(graph) for _ in range(args.repeats)]
            for loc, dr, _, locality, update, _ in scenarios(graph, labels, seed, scale=True):
                if locality != "uniform":
                    continue
                updated, _ = change(graph, update)
                for workload, queries in batches(graph, seed):
                    for rep in range(args.repeats):
                        methods = list(METHODS)
                        Random(10141 + rep + 13 * count).shuffle(methods)
                        rows = {}
                        for method in methods:
                            rows[method] = run(graph, update, queries, method, old[rep])
                        truth = rows["direct"][0]
                        if n <= 9 and rep == 0:
                            audit(graph, update, queries, truth)
                        for method in METHODS:
                            answers, stats = rows[method]
                            for (s,t), ans, ref in zip(queries, answers, truth, strict=True):
                                assert ans.value == ref.value and separates(ans.side, s, t)
                                assert capacity(updated, ans.side) == ref.value
                            row = dict(n=n, family=family, regime=regime, seed=seed,
                                       location=loc, direction=dr, u=update[0], v=update[1],
                                       new_capacity=update[2], workload=workload, repetition=rep,
                                       unique_pairs=len({tuple(sorted(p)) for p in queries}),
                                       method=method, distinct_misses="", fallback_mode="")
                            row.update(stats)
                            if writer is None:
                                writer = csv.DictWriter(f, fieldnames=list(row))
                                writer.writeheader()
                            writer.writerow(row)
                        adaptive = rows["adaptive"][1]
                        assert adaptive["hits"] == rows["all"][1]["hits"] == rows["memo"][1]["hits"]
                        assert adaptive["distinct_misses"] == rows["memo"][1]["warm_flows"]
                        assert adaptive["warm_flows"] == min(n - 1, adaptive["distinct_misses"])
                    count += 1
            f.flush()
    print(f"{count} held-out cells / {count * len(METHODS) * args.repeats} timing rows; "
          "all flow bounds and answer comparisons passed")


if __name__ == "__main__":
    main()
