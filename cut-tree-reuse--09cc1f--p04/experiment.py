"""Run paired cost comparisons; keep per-cell raw measurements."""
import argparse
import csv
from pathlib import Path
from random import Random
from itertools import product

import networkx as nx

from cuts import audit, capacity, change, run, separates, snapshot
from workloads import FAMILIES, REGIMES, instance, scenarios

METHODS = ("all", "single", "rebuild", "direct")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("output", type=Path)
    opts = args.parse_args()
    cases = list(product([9, 16], FAMILIES, REGIMES, [11, 29, 47]))
    cases += list(product([64], FAMILIES, REGIMES, [11]))
    # Warm dispatch caches before taking timings. Untimed validation follows each cell.
    warm, _ = instance(9, "grid", "tie", 0)
    for method in METHODS:
        run(warm, (0, 1, 3), [(0, 1)], method)
    count = 0
    writer = None
    with opts.output.open("w", newline="") as target:
        for n, family, regime, seed in cases:
            graph, labels = instance(n, family, regime, seed)
            old = snapshot(graph)
            for location, direction, size, locality, update, pairs in scenarios(
                    graph, labels, seed, scale=n == 64):
                methods = list(METHODS)
                Random(347 + count).shuffle(methods)
                outputs = {}
                measures = {}
                for method in methods:
                    outputs[method], measures[method] = run(graph, update, pairs, method, old)
                expected = [a.value for a in outputs["direct"]]
                new, _ = change(graph, update)
                for method, answers in outputs.items():
                    if n <= 9:
                        audit(graph, update, pairs, answers)
                    for (s, t), value, ans in zip(pairs, expected, answers, strict=True):
                        assert ans.value == value and separates(ans.side, s, t)
                        assert capacity(new, ans.side) == value
                assert measures["all"]["hits"] >= measures["single"]["hits"]
                for method in METHODS:
                    row = dict(n=n, family=family, regime=regime, seed=seed,
                               location=location, direction=direction, size=size, locality=locality,
                               u=update[0], v=update[1], before=graph[update[0]][update[1]]["capacity"],
                               after=update[2], method=method, **measures[method])
                    if writer is None:
                        writer = csv.DictWriter(target, fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                count += 1
            target.flush()
    print(f"{count} paired cells; {count * len(METHODS)} rows; NetworkX {nx.__version__}")


if __name__ == "__main__":
    main()
