"""Compare connectivity and local component counts with an exhaustive partition oracle."""
from itertools import combinations, product
from fractions import Fraction
import json

nodes = range(4)
pairs = list(combinations(nodes, 2))
labels = list(product(nodes, repeat=4))
contexts = ('101', '101', '102', '103')
measurements = (25, 35, None, 0)
assert sum(Fraction(p, 100) for p in measurements[:2]) == Fraction(3, 5)

def connected(edges):
    parent = list(nodes)
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(b)] = find(a)
    return [find(i) for i in nodes]

for mask in range(1 << len(pairs)):
    edges = [p for i, p in enumerate(pairs) if mask & (1 << i)]
    found = connected(edges)
    valid = [lab for lab in labels if all(lab[a] == lab[b] for a, b in edges)]
    assert len(set(found)) == max(len(set(lab)) for lab in valid)
    for context in set(contexts):
        indices = [i for i in nodes if contexts[i] == context]
        assert len({found[i] for i in indices}) == max(len({lab[i] for i in indices}) for lab in valid)
print(json.dumps(dict(graphs=64, assignments_per_graph=256, local_scopes=3,
                      context_101_eve="0.60", context_102_measured=0,
                      context_103_measured=1, crossing_chain=connected([(0,1),(1,2)]))))
