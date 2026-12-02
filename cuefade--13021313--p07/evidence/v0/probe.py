"""Two affine ramps at a deliberately off-grid replacement time."""
from fractions import Fraction as F

first = lambda t: F(255 * t, 1000)
handoff = first(375)
print("time_ms exact dmx")
for t in (250, 375, 500, 625, 875):
    v = first(t) if t < 375 else handoff * max(0, 875 - t) / 500
    print(t, v, int(v + F(1, 2)))
assert handoff == F(765, 8)
assert handoff * F(375, 500) == F(2295, 32)
