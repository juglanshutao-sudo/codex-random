"""Reproduce V0: compare the fitted two-item contrast with an independent scalar root."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import fit

# For three A>B and one B>A, s_A = -s_B and d = s_A - s_B.
# The derivative of 3 log(1+exp(-d)) + log(1+exp(d)) + d^2/4 is:
def derivative(d):
    return 4 / (1 + math.exp(-d)) - 3 + d / 2

lo, hi = 0, 5
for _ in range(80):
    mid = (lo + hi) / 2
    if derivative(mid) > 0:
        hi = mid
    else:
        lo = mid
ref = (hi + lo) / 2
scores, cov, _, residual = fit(3, {(0, 1): 3, (1, 0): 1})
d = scores[0] - scores[1]
print(f"3 A>B, 1 B>A; C unobserved. Scalar root {ref:.9f}; fitted difference {d:.9f}.")
print(f"Unobserved C score {scores[2]:.4f}, SD {math.sqrt(cov[2][2]):.4f}.")
print(f"Maximum absolute gradient {residual:.3g}.")
assert abs(d - ref) < 1e-8 and scores[2] == 0 and cov[2][2] == 1
