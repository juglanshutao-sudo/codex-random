"""V0 feasibility: one unit pulse on 30 February of a 360-day year."""
from fractions import Fraction as F

left, right = F(59, 360), F(60, 360)
pieces = {}
for day in range(366):
    overlap = min(right, F(day + 1, 366)) - max(left, F(day, 366))
    if overlap > 0:
        pieces[day + 1] = overlap / (right - left)
assert pieces == {60: F(1, 61), 61: F(60, 61)}
print("360-day Feb 30, pulse=1 -> leap target ordinals (one-based)")
for day, amount in pieces.items():
    print(f"{day}: {amount}")
print(f"observed annual amount: {sum(pieces.values())}")
