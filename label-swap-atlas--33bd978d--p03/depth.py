"""Exploratory analysis of the minimum number of local-search placements to move."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path

from atlas import Graph, Map, exact, graph, swap_search
from lab import read, write
from verify import validate


def minimum_release(g, baseline):
    if len(exact(g).picks) == len(baseline):
        return {"min_release": None, "subproblems": 0}
    subproblems = 0
    for size in range(len(baseline) + 1):
        for removed in combinations(baseline, size):
            subproblems += 1
            kept = set(baseline).difference(removed)
            unavailable = 0
            for v in kept:
                unavailable |= g.edges[v] | (1 << v)
            remaining = tuple(tuple(v for v in group if not unavailable & (1 << v))
                              for group in g.groups)
            tail = exact(Graph(g.candidates, g.edges, remaining)).picks
            if len(kept) + len(tail) > len(baseline):
                better = tuple(sorted(kept.union(tail)))
                return {"min_release": size, "removed": sorted(set(baseline).difference(better)),
                        "better": better, "subproblems": subproblems}
    raise RuntimeError("Improvement promised by exact solve was not found")


def run(folder):
    rows = []
    for item in read(folder/"maps.json"):
        case = Map.load(item)
        g = graph(case)
        initial = swap_search(g)
        row = minimum_release(g, initial.picks)
        def pairs(selection):
            return [(g.candidates[v].i, g.candidates[v].corner) for v in selection]
        for key in ("removed", "better"):
            if key in row:
                row[key] = pairs(row[key])
        if row["min_release"] is not None:
            assert row["min_release"] == len(row["removed"])
            assert len(row["better"]) > len(initial.picks)
            validate(case, row["better"])
        rows.append({"name":case.name, "baseline":pairs(initial.picks), **row})
    write(folder/"escape-depth.json", rows)
    crowded = [r for r in rows if r["name"].startswith(("cluster-", "corridor-"))]
    print("Crowded forward maps, minimum placements released for any improvement:",
          dict(Counter(r["min_release"] for r in crowded)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path(__file__).parent/"evidence")
    run(p.parse_args().out)
