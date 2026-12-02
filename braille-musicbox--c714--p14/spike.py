"""Exact cost comparison on a tiny phrase."""
from itertools import product
from engine import choices, connection, parse_score, solve, static_cost

_, phrase = parse_score("C E4 1\nF F4 1\nG D4 1")
layers, suffix = solve(phrase)
costs = []
for path in product(*layers):
    vertical = sum(static_cost(e, v) for e, v in zip(phrase, path))
    horizontal = sum(fee for a, b in zip(path, path[1:]) for _, _, fee in connection(a, b))
    costs.append(vertical + horizontal)
best = choices(None, suffix[0])[0][0]
print(f"layers={[len(x) for x in layers]} exhaustive_paths={len(costs)} exhaustive_min={min(costs)} dynamic_min={best}")
assert best == min(costs)
