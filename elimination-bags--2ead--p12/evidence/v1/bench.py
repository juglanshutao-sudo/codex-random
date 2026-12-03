"""Bound exact mode on five seeded or extremal graphs at the 16-vertex limit."""
from itertools import combinations
from pathlib import Path
import json
import platform
import random
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from exact import EXACT_LIMIT, optimal_order

results = []
for density in (0, .15, .4, .7, 1):
    n = EXACT_LIMIT
    rng = random.Random(1216)
    graph = [0] * n
    for u, v in combinations(range(n), 2):
        if rng.random() < density:
            graph[u] |= 1 << v
            graph[v] |= 1 << u
    start = perf_counter()
    width, order = optimal_order(graph)
    results.append(dict(density=density, width=width, seconds=round(perf_counter() - start, 4)))
print(json.dumps(dict(python=platform.python_version(), platform=platform.machine(), seed=1216,
                      n=n, subsets=1 << n, results=results), indent=2))
