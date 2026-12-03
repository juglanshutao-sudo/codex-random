"""Unequal axis spacing, independent x/y intersection, with a counterexample."""
from itertools import product
from math import log, exp

# input A and B contact horizontal coordinates are 0 and 120 mm.
# C lives at x=48; log scales have 24/.6, 24/.4, and 24 mm per nat.
a, b = 3, 4
p = 40 * log(a)
q = 60 * log(b)
def cross(y0, y1):
    return y0 + 48 * (y1 - y0) / 120
r = cross(p, q)
delta = 0.6 * 0.3 + 0.4 * 0.6
print('truth', a*b, 'read', exp(r/24), 'delta_mm', delta)
for s, t in product((-1, 1), repeat=2):
    shift = cross(p+s*0.3, q+t*0.6)-r
    assert abs(shift) <= delta+1e-12
    print('corner', s, t, 'delta_y', round(shift, 9))
assert abs(exp(r/24)-12) < 1e-12
assert exp(r/24) > 10  # a centre scale ending at 10 has no reading
print('wrong midpoint', exp((p+q)/48), 'short scale [1,10]: OUTSIDE')
