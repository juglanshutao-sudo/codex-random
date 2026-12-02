"""Tiny independent inverse-image check for the diagonal y=x."""
from itertools import product

pins = [(0.74, 0.29), (0.50, 0.50), (1.20, 0.12)]
for p in pins:
    candidates = sorted({q for q in (p, p[::-1]) if all(0 <= t <= 1 for t in q)})
    if p[1] > p[0]:
        candidates.clear()
    print(f"pin {p} -> {candidates}")
area = sum(1 for x, y in product(range(8), repeat=2) if y <= x)
assert area == 36
