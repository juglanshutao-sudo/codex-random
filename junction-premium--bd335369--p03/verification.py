"""Small-graph cross-checks, using Prim on every optional-vertex subset."""
import json
from itertools import combinations
from math import inf
from random import Random

from steiner import Graph, family, solve, pair


def oracle(g):
    optional = sorted(g.adj.keys() - set(g.terminals))
    best = inf
    for n in range(len(optional) + 1):
        for chosen in combinations(optional, n):
            want = set(g.terminals) | set(chosen)
            seen = {g.terminals[0]}
            total = 0
            while seen != want:
                crossing = [(w, v) for u in seen for v, w in g.adj[u] if v in want - seen]
                if not crossing:
                    break
                price, nxt = min(crossing)
                total += price
                seen.add(nxt)
            if seen == want:
                best = min(best, total)
    return best


def sparse(seed):
    rng = Random(seed)
    nodes = list("ABCDEFGH")[:rng.randint(4, 8)]
    t = sorted(rng.sample(nodes, rng.randint(2, min(7, len(nodes)))))
    edges = {pair(nodes[i], rng.choice(nodes[:i])): rng.randint(1, 7) for i in range(1, len(nodes))}
    for a, b in combinations(nodes, 2):
        if (a, b) not in edges and rng.random() < 0.25:
            edges[a, b] = rng.randint(1, 7)
    return Graph.read({"terminals": t, "edges": [[a, b, w] for (a, b), w in edges.items()]})


def validate():
    for k in range(2, 8):
        for d in range(1, 12):
            g = family(k, 4, d)
            result = solve(g)
            assert result["optimum"]["cost"] == oracle(g) == min(4*k, (k-1)*d)
            assert result["kmb"]["cost"] == ((k-1)*d if d <= 8 else 4*k)
            assert result["one_hub"]["cost"] == result["optimum"]["cost"]
        assert solve(family(k, 4, 8), "many")["kmb"]["cost"] == 4*k
    for radius in (1, 2):
        for seed in range(32):
            g = family(5, 4, 7, radius, seed)
            assert solve(g)["optimum"]["cost"] == oracle(g)
    for seed in range(100):
        g = sparse(seed)
        actual = solve(g)
        assert actual["optimum"]["cost"] == oracle(g)
        one = actual["one_hub"]
        assert one is None or one["cost"] >= actual["optimum"]["cost"]
        assert actual["kmb"]["cost"] * len(g.terminals) <= 2*(len(g.terminals)-1)*actual["optimum"]["cost"]
        names = dict(zip(sorted(g.adj), reversed(sorted(g.adj))))
        renamed = Graph.read({"terminals": [names[t] for t in g.terminals],
                              "edges": [[names[a], names[b], w] for (a,b),w in g.weights.items()]})
        assert solve(renamed)["optimum"]["cost"] == actual["optimum"]["cost"]
    example = solve(family(5, 4, 9))
    assert (example["kmb"]["closure_sum"], example["kmb"]["cost"]) == (32, 20)
    two = Graph.read({"terminals": list("ABCD"), "edges":
                      [["A","X",2], ["B","X",2], ["X","Y",1], ["C","Y",2], ["D","Y",2]]})
    assert solve(two)["one_hub"] is None and solve(two)["optimum"]["cost"] == oracle(two) == 9
    for obj in [None, {}, {"terminals":["a","b"],"edges":[["a","b",True]]},
                {"terminals":["a","b"],"edges":[["a","b",1],["b","a",2]]},
                {"terminals":["a","b"],"edges":[["a","x",1],["b","y",1]]}]:
        try:
            Graph.read(obj)
        except ValueError:
            continue
        raise AssertionError(obj)
    return {"symmetric_cells": 66, "tie_boundary_cells": 6, "perturbed_oracles": 64,
            "sparse_oracles": 100, "renamed_graphs": 100, "invalid_graphs": 5,
            "shared_path_costs": [32,20], "two_hub_exact": 9, "passed": True}


def verify_witness(obj, use_oracle=False):
    """Replay every solution field, then optionally compare its optimum with subset-Prim."""
    g = Graph.read(obj)
    saved = obj.get("solution")
    if not isinstance(saved, dict):
        raise ValueError("missing solution to check")
    rule = obj.get("tie_rule", saved.get("tie_rule"))
    if rule not in ("first", "few", "many"):
        raise ValueError("unknown tie_rule")
    actual = solve(g, rule)
    if json.dumps(saved, sort_keys=True) != json.dumps(actual, sort_keys=True):
        raise ValueError("saved solution differs from recomputed trees, paths or prices")
    result = {"replayed": True, "tie_rule": rule, "ratio": actual["ratio"],
              "kmb": actual["kmb"]["cost"], "optimum": actual["optimum"]["cost"]}
    if use_oracle:
        if len(g.adj) - len(g.terminals) > 12:
            raise ValueError("subset-Prim checks support up to 12 optional vertices")
        reference = oracle(g)
        if reference != result["optimum"]:
            raise ValueError("stored optimum differs from independent subset-Prim")
        result["subset_prim_optimum"] = reference
    return result
