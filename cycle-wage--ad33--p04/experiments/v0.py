"""A first primal/dual experiment on one strongly connected graph."""
import json
import sys
from pathlib import Path
from fractions import Fraction
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from karp import component_mean

arcs = [(0, 1, -5), (1, 0, 2), (1, 2, 0), (2, 1, 0), (2, 2, -1)]
counts = {"dp_scans": 0, "dp_updates": 0}
q = component_mean(3, arcs, counts)
# All simple cycles of this fixed five-arc graph, by edge index.
cycles = [[0, 1], [2, 3], [4]]
means = [Fraction(sum(arcs[i][2] for i in c), len(c)) for c in cycles]
a, b = q.as_integer_ratio()
h = [0, 0, 0]
for _ in range(2):
    for u, v, w in arcs:
        h[v] = min(h[v], h[u] + b * w - a)
slack = [b*w - a + h[u] - h[v] for u, v, w in arcs]
assert q == min(means) == Fraction(-3, 2)
assert all(s >= 0 for s in slack) and all(slack[i] == 0 for i in cycles[0])
print(json.dumps(dict(arcs=arcs, enumerated_cycles=cycles, means=list(map(str, means)),
                      karp=str(q), potential=h, reduced_cost=slack, counts=counts), indent=2))
