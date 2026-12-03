"""Matched endpoint-order sensitivity study on the original factorial matrix."""
import argparse
import csv
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from cuts import audit, bottlenecks, capacity, change, run, separates, snapshot
from workloads import FAMILIES, REGIMES, instance, scenarios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = list(product([9, 16], FAMILIES, REGIMES, [11, 29, 47]))
    cases += list(product([64], FAMILIES, REGIMES, [11]))
    count = 0
    writer = None
    with args.output.open("w", newline="") as f:
        for n, family, regime, seed in cases:
            graph, labels = instance(n, family, regime, seed)
            old = snapshot(graph)
            for loc, dr, size, locality, update, pairs in scenarios(graph, labels, seed, n == 64):
                reverse = [(t, s) for s, t in pairs]
                methods = list(product(("single", "uniform", "all"), ("forward", "reverse")))
                Random(2901 + count).shuffle(methods)
                results = {}
                for method, order in methods:
                    q = pairs if order == "forward" else reverse
                    results[method, order] = run(graph, update, q, method, old)
                updated, delta = change(graph, update)
                oracle, _ = run(graph, update, pairs, "direct")
                if n <= 9:
                    audit(graph, update, pairs, oracle)
                interior = 0
                expected = Fraction(0)
                for i, (s, t) in enumerate(pairs):
                    hits = {}
                    for key, (answers, _) in results.items():
                        ans = answers[i]
                        assert ans.value == oracle[i].value == capacity(updated, ans.side)
                        assert separates(ans.side, s, t)
                        hits[key] = ans.source == "old-witness"
                    fwd, rev = hits["single", "forward"], hits["single", "reverse"]
                    multiple = hits["all", "forward"]
                    assert hits["all", "reverse"] == multiple
                    assert hits["uniform", "forward"] == hits["uniform", "reverse"]
                    if hits["uniform", "forward"]:
                        assert results["uniform", "forward"][0][i].side == results["uniform", "reverse"][0][i].side
                    assert multiple or not (fwd or rev or hits["uniform", "forward"])
                    interior += int(multiple and not (fwd or rev))
                    _, edges = bottlenecks(old, s, t)
                    valid = sum(delta == 0 or (delta < 0) == separates(old.sides[e], *update[:2])
                                for e in edges)
                    expected += Fraction(valid, len(edges))
                if delta > 0:
                    assert interior == 0
                for method, order in sorted(methods):
                    stats = results[method, order][1]
                    row = dict(n=n, family=family, regime=regime, seed=seed, location=loc,
                               direction=dr, size=size, locality=locality, method=method, order=order,
                               interior_only=interior, uniform_expectation=str(expected), **stats)
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                count += 1
            f.flush()
    print(f"{count} cells / {6 * count} method-order rows; all paired assertions passed")


if __name__ == "__main__":
    main()
