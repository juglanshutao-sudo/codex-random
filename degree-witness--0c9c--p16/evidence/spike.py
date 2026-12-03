"""Probe two shortcuts against truth from complete enumeration of 3x3 matrices."""
from itertools import product

realizable = set()
for cells in product(range(2), repeat=9):
    left = tuple(sum(cells[3*i:3*i+3]) for i in range(3))
    right = tuple(sum(cells[j::3]) for j in range(3))
    realizable.add((left, right))

false_accept = []
prefix_misses = []
for left in product(range(4), repeat=3):
    for right in product(range(4), repeat=3):
        if sum(left) != sum(right):
            continue
        exists = (left, right) in realizable
        if not exists:
            false_accept.append((left, right))
        sorted_left = sorted(left, reverse=True)
        passes = all(sum(sorted_left[:k]) <= sum(min(k, r) for r in right) for k in (1, 2, 3))
        if passes != exists:
            prefix_misses.append((left, right))
print("3 × 3 matrices scanned:", 2**9, "| distinct margins:", len(realizable))
print("Bounded, equal-total margins falsely accepted by total-only:", len(false_accept))
print("First false acceptance:", false_accept[0])
print("Gale–Ryser disagreements:", len(prefix_misses))
assert false_accept and not prefix_misses
