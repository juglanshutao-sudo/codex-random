"""One-interval midpoint integration; independent of the Monte Carlo sampler."""
from math import erfc, exp, pi, sqrt

h = 1.0
dx = 1 / 4096
mass = 0.0
for i in range(16 * 4096):
    x = -8 + (i + 0.5) * dx
    q = 1.0 if x >= h else exp(-2 * h * (h - x))
    mass += q * exp(-x * x / 2) * dx / sqrt(2 * pi)
exact = erfc(h / sqrt(2))
print(f"grid=1 h={h} integral={mass:.12g} exact={exact:.12g} absolute_error={abs(mass-exact):.4g}")
assert abs(mass - exact) < 1e-7
