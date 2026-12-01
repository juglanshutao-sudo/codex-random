"""V0: two representable factors in the only feasible path."""
import math
from fractions import Fraction

q = Fraction(1, 10**200 + 1)
p = float(q)
weights = [0.0, p * p]
print("log reference (two factors):", -2 * math.log(q.denominator))
print("raw total:", sum(weights))
print("normalization denominator:", sum(weights))
print("log-space total:", 2 * math.log(p))
assert q * q > 0 and sum(weights) == 0
assert abs(2 * math.log(p) + 2 * math.log(q.denominator)) < 1e-8
