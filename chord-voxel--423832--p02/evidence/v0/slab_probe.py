"""V0 one-dimensional case with an analytic answer, using rational arithmetic."""
from fractions import Fraction as Q
import json

a, b = Q(1, 8), Q(63, 8)
left, right = Q(3), Q(4)
expected = max(Q(0), min(right, b) - max(left, a))
results = {}
for n in (4, 8, 16, 32):
    step = (b - a) / n
    inside = sum(left <= a + (Q(1, 2) + i) * step < right for i in range(n))
    results[n] = float(inside * step)
print(json.dumps({"oracle": float(expected), "midpoint": results}, indent=2))
