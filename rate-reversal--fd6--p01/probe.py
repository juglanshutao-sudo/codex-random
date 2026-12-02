"""V0: can a strict crude reversal coexist with exact component balance?"""
from fractions import Fraction as F

a, b = (F(9, 10), F(30, 100)), (F(80, 100), F(2, 10))
pa, pb = (F(1, 11), F(10, 11)), (F(10, 11), F(1, 11))
crude = F(39, 110) - F(82, 110)
within = sum((p + q) * (x - y) / 2 for p, q, x, y in zip(pa, pb, a, b))
mix = sum((p - q) * (x + y) / 2 for p, q, x, y in zip(pa, pb, a, b))
assert crude < 0 and all(x > y for x, y in zip(a, b))
assert crude == mix + within
# Omit A's 9/10. Standardize both groups to a target with equal strata.
corners = [(unknown - b[0] + a[1] - b[1]) / 2 for unknown in (0, 1)]
assert corners == [F(-7, 20), F(3, 20)]
print(f"complete: within={within} composition={mix} crude={crude}")
print(f"mask A[0]: lower={corners[0]} upper={corners[1]} truth=1/10")
