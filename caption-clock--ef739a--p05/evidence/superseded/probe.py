"""V0: three sync events, two speeds, one caption spanning the change."""
from fractions import Fraction

anchors = [(0, 1000), (4000, 5200), (8000, 9000)]

def estimate(x, a, b):
    return a[1] + Fraction((x - a[0]) * (b[1] - a[1]), b[0] - a[0])

middle = estimate(4000, anchors[0], anchors[-1])
print(f"Two-point fit at middle: {middle} ms (observed 5200 ms)")
start = estimate(3000, *anchors[:2])
end = estimate(5000, *anchors[1:])
assert (start, end) == (4150, 6150)
print(f"Crossing interval: [{start}, {end}) ms")
