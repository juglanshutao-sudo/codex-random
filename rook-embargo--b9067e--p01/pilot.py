"""V0: independently enumerate the two preregistered 4×4 examples."""
from itertools import permutations

for name, forbidden, expected in [
    ("same row", {(0, 0), (0, 1)}, 12),
    ("separate rows and columns", {(0, 0), (1, 1)}, 14),
]:
    allowed = sum(all((r, c) not in forbidden for r, c in enumerate(p))
                  for p in permutations(range(4)))
    inverted = sum(all((r, c) in forbidden for r, c in enumerate(p))
                   for p in permutations(range(4)))
    print(f"{name}: expected={expected} enumerated={allowed} inverted={inverted}")
    if allowed != expected or allowed == inverted:
        raise SystemExit("failed polarity check")
