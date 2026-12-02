"""不依赖作品实现的概念检验。"""
from fractions import Fraction
from math import pi, sqrt

k2 = Fraction(1, 12)
h = Fraction(1, 5)
partner = k2 / h
equivalent = h + k2 / h
assert 2*h / equivalent == Fraction(24, 37)
assert (h + partner) / equivalent == 1
assert partner == Fraction(5, 12)
print(f"mirror / true g = {2*h / equivalent}; conjugate radius = {partner} m")
for offset in (0.0005, 0.060):
    ell = 2*sqrt(k2) + offset
    period = 2*pi*sqrt(ell / 9.80665)
    for delta in (-0.0005, 0, 0.0005):
        measured = 9.80665*((period + delta)/(2*pi))**2
        disc = measured**2 - 4*k2
        roots = [(measured + s*sqrt(disc))/2 for s in (-1, 1)] if disc >= 0 else []
        print(f"offset={offset:.4f} m delta={delta*1000:+.1f} ms radii={roots}")
