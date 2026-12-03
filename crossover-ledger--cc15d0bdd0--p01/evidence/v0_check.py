"""Enumerate all 64 equiprobable noise signs for one AB and one BA user."""
from itertools import product
from statistics import mean, pvariance

for delta in (-4, 0, 4):
    paired, first = [], []
    for u, v, e, f, g, h in product((-1, 1), repeat=6):
        # Each pair shares a person score. B directly adds 2, period 2 adds 3.
        a1, b2 = 3*u + 2*e, 3*u + 2*f + 2 + 3 + delta/2
        b1, a2 = 3*v + 2*g + 2, 3*v + 2*h + 3 - delta/2
        paired.append(((b2 - a1) + (b1 - a2))/2)
        first.append(b1 - a1)
    print(f"delta={delta:+d} paired E={mean(paired):g} Var={pvariance(paired):g}"
          f" first E={mean(first):g} Var={pvariance(first):g}")
    assert (mean(paired), pvariance(paired)) == (2+delta/2, 4)
    assert (mean(first), pvariance(first)) == (2, 26)
