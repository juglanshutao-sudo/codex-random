"""Exact-arithmetic feasibility probe. Run python3 v0.py."""
from fractions import Fraction as F
from itertools import accumulate

def phase_variances(y, m):
    x = list(accumulate(y, initial=0))
    d1 = [F(x[i + m] - x[i], m) for i in range(len(x) - m)]
    d2 = [b - a for a, b in zip(d1, d1[m:])]
    d3 = [b - a for a, b in zip(d2, d2[m:])]
    return sum(v*v for v in d2) / (2*len(d2)), sum(v*v for v in d3) / (6*len(d3))

if __name__ == "__main__":
    for m in [1, 3, 6]:
        ramp = phase_variances([3*i-21 for i in range(18)], m)
        curved = phase_variances([2*i*i+3*i-21 for i in range(18)], m)
        assert ramp == (F((3*m)**2, 2), 0)
        assert curved[1] == F((4*m*m)**2, 6)
        print(f"m={m}  ramp AVAR={ramp[0]}  ramp HVAR={ramp[1]}  curved HVAR={curved[1]}")
