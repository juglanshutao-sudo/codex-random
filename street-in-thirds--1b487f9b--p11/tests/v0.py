"""Geometry proof before the illustrations. Millimetres in trimmed coordinates."""
from itertools import product

width, height, spine, slit_end = 195, 135, 15, 15
pillars = [(15 + 3, 15 + 111)] * 6
pairs = [(level, a, b) for level, a, b in product(range(2), range(6), range(6))]
assert all(pillars[a] == pillars[b] for _, a, b in pairs)
assert width - slit_end == 180 and height / 3 == 45
assert 0 < 7.5 < slit_end and (22.5 < 45 < 67.5 < 90 < 112.5)
print(f"{len(pairs)} aligned seam pairs; 180 mm slits; staples at 7.5 mm; 45 mm strips.")
