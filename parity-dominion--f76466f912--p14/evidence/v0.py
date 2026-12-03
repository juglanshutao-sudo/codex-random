"""Prototype: compare whole-component parity with an enumerated bad lasso."""
from itertools import product

edges = {0: (1,), 1: (1, 2), 2: (1,)}
priority = {0: 0, 1: 1, 2: 2}
component = (1, 2)
print("whole-component verdict from {1,2}:", max(priority[v] for v in component) % 2)
for choices in product(*(edges[v] for v in edges)):
    path = []
    vertex = 0
    while vertex not in path:
        path.append(vertex)
        vertex = choices[vertex]
    i = path.index(vertex)
    cycle = path[i:] + [vertex]
    print("moves", choices, "prefix", path[:i+1], "cycle", cycle,
          "winner", max(priority[v] for v in cycle) % 2)
