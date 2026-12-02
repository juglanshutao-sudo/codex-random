"""Compare a largest-first workshop shortcut with bounded enumeration."""
from itertools import product

pieces = [6, 5, 5]
target = 10
rest = target
picked = []
for piece in pieces:
    if piece <= rest:
        picked.append(piece)
        rest -= piece
possibilities = {sum(value * take for value, take in zip(pieces, mask))
                 for mask in product((0, 1), repeat=len(pieces))}
print("Center distance 20 mm, angle 30 degrees -> target 10 mm")
print("Descending greedy:", picked, "mm; error:", rest, "mm")
print("Reachable heights (mm):", sorted(possibilities))
print("Best absolute error (mm):", min(abs(h - target) for h in possibilities))
assert rest == 4 and 10 in possibilities
