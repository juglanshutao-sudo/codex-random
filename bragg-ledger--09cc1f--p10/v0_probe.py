"""Feasibility probe independent of the main implementation."""
from fractions import Fraction
from itertools import product

roots = (1, 1j, -1, -1j)
tested = 0
for h, k, l in product(range(-5, 6), repeat=3):
    body = 1 + roots[(2 * (h + k + l)) % 4]
    face = 1 + sum(roots[2 * n % 4] for n in (h+k, k+l, l+h))
    assert (body == 0) == bool((h+k+l) % 2)
    assert (face != 0) == (h % 2 == k % 2 == l % 2)
    tested += 1
delta = Fraction(1, 10**16)
assert 1 + delta != 1 and float(1 + delta) == 1
assert (1 - (1 + delta))**2 > 0
print(f'{tested} integer triples × 2 centering rules verified, origin included.')
print('At delta=10^-16, exact residual intensity:', delta**2)
print('Binary64 subtraction of the two weights:', 1 - float(1 + delta))
