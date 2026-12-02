"""Reproduce the corner-cutting risk on two adjacent annular cells."""
from math import hypot

# 100 x 70 paper, 5 mm inset, route 5 mm deep. The model corner
# lies at (90, 10). Its two neighboring centers are 5 mm away.
top, corner, right = (85, 10), (90, 10), (90, 15)
direct_midpoint = tuple((a+b)/2 for a,b in zip(top, right))
error = hypot(direct_midpoint[0]-corner[0], direct_midpoint[1]-corner[1])
assert error > 3.5
assert top[1] == corner[1] and corner[0] == right[0]
assert hypot(top[0]-corner[0], top[1]-corner[1]) + hypot(right[0]-corner[0], right[1]-corner[1]) == 10
print(f"Direct center chord misses the corner by {error:.3f} mm.")
print("Passing through the shared miter gives a continuous 10.000 mm two-leg route.")
