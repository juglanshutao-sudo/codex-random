"""独立等距手算基线。"""
from fractions import Fraction
from math import pi, sin
for count in (3, 5, 7):
    step = Fraction(84, count)
    gap = 42 * sin(pi/count) - 20
    print(count, 'phase', step, 'clearance_mm', round(gap, 6), 'pass', step.denominator == 1 and gap > 0)
