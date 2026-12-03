"""Boundary and exact regression checks, independent of the benchmark table."""
import argparse
from itertools import combinations
import json
from random import Random

from cuts import METHODS, audit, parse_case, run, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="include V2 and V3 strategies")
    extended = parser.parse_args().extended
    methods = METHODS if extended else ("single", "all", "rebuild", "direct")
    counts = dict(graphs=0, updates=0, pair_answers=0, old_witnesses=0, invalid_rejected=0)
    for n in range(2, 10):
        pairs = list(combinations(range(n), 2))
        for seed in range(5):
            rnd = Random(103 * n + seed)
            if seed == 0:
                # Single zero or positive edge; other vertices isolated.
                edges = [[0, 1, n % 2]]
            elif seed == 1:
                edges = [[u, v, 0] for u, v in pairs]
            else:
                palette = [0, 1, 1, 2, 2**64 + 1] if seed == 4 else [0, 1, 2, 5]
                edges = [[u, v, rnd.choice(palette)] for u, v in pairs
                         if (u, v) == (0, 1) or rnd.random() < 0.41]
            counts["graphs"] += 1
            for u, v, cap in [edges[0], *edges[1:2]]:
                for new in sorted({0, cap, cap + 1, cap + 2**64}):
                    graph, change, queries = parse_case(dict(
                        n=n, edges=edges, update=[u, v, new],
                        queries=pairs + [pairs[0][::-1], pairs[-1]]))
                    counts["updates"] += 1
                    old = snapshot(graph)
                    assert old.flows == n - 1
                    hits = {}
                    for method in methods:
                        ans, stats = run(graph, change, queries, method, old)
                        assert audit(graph, change, queries, ans) == "exhaustive"
                        hits[method] = stats["hits"]
                        counts["pair_answers"] += len(ans)
                        counts["old_witnesses"] += stats["hits"]
                        if method in ("single", "all", "uniform"):
                            assert stats["warm_flows"] == len(ans) - stats["hits"]
                        if method == "adaptive":
                            assert stats["warm_flows"] == min(n - 1, stats["distinct_misses"])
                        if method == "memo":
                            assert stats["warm_flows"] == stats["distinct_misses"]
                    assert hits["all"] >= hits["single"]
                    if extended:
                        assert hits["all"] == hits["adaptive"] == hits["memo"]
                        assert hits["all"] >= hits["uniform"]
    valid = dict(n=3, edges=[[0, 1, 2]], update=[0, 1, 1], queries=[[0, 1]])
    invalid = [dict(n=True), dict(n=1), dict(edges=[]), dict(edges=[[1, 0, 2], [0, 1, 2]]),
               dict(edges=[[1, 1, 3]]), dict(edges=[[0, 1, 0.4]]), dict(update=[1, 2, 5]),
               dict(update=[0, 1, -1]), dict(queries=[[0, 0]]), dict(queries=[[0, 3]])]
    for patch in invalid:
        try:
            parse_case(valid | patch)
        except ValueError:
            counts["invalid_rejected"] += 1
        else:
            raise AssertionError(patch)
    for method in methods:
        args = parse_case(valid | dict(queries=[]))
        answers, _ = run(*args, method)
        assert not answers
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
