"""A stable polynomial and a zero-drive, two-state integer orbit."""
from fractions import Fraction
import math


def outputs(quantize):
    y1, y2 = 1, -1
    for _ in range(8):
        y = quantize(Fraction(-12 * y1 + y2, 16))
        yield y
        y1, y2 = y, y1


radius = (0.75 + math.sqrt(0.75**2 + 0.25)) / 2
fixed = list(outputs(round))
linear = list(outputs(Fraction))
assert radius < 1 and fixed == [-1, 1] * 4 and 0 < linear[-1] < 1
print(f"pole radius = {radius:.12f}")
print("outputs (LSB), nearest even:", fixed)
print("unrounded output at step 8 (LSB):", linear[-1], "=", float(linear[-1]))
