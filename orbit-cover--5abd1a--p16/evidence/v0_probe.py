"""Compare named-domino permutations with shape-group tilings on 2 x 3."""
from itertools import combinations, permutations

board = set(range(6))
placements = [(a, b) for a, b in combinations(board, 2)
              if abs(a // 3 - b // 3) + abs(a % 3 - b % 3) == 1]
ordered = [p for p in permutations(placements, 3) if set().union(*map(set, p)) == board]
canonical = {tuple(sorted(p)) for p in ordered}
print("2 x 3, 3 identical dominoes")
print("translated orientations", len(placements))
print("labelled assignments", len(ordered), "geometric tilings", len(canonical))
for p in sorted(canonical):
    print(p)
assert len(ordered) == 18 and len(canonical) == 3
