"""Reproduce the conditioning failure that drove the solver design (stdlib)."""
from math import exp, expm1, log

# Construct R values with precisely known solution Rs=pi: a=-log(1-p), b=-log(p).
# At p=1e-28, -log(1-p) rounds to zero in floating-point. Use its limit p.
p = 1e-28
a, b = p, -log(p)
for scale in (0.9, 1, 1.1):
    naive = exp(-a/scale) + exp(-b/scale) - 1
    balanced = log(-expm1(-a/scale)) + b/scale
    print(f"Rs/pi={scale:.1f} naive={naive:g} log-balance={balanced:+.9g}")
