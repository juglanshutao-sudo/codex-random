"""Independent four-sieve preflight. No implementation dependency."""
from math import exp, log, sqrt, isclose
apertures = [0.5, 1, 2, 4]
# Measured mass passing each aperture, from the pan upwards.
passing = [20, 50, 50, 80]
assert 10 < passing[0] and 90 > passing[-1]
flat = [d for d, p in zip(apertures, passing) if p == 50]
assert flat == [1, 2]
size = exp(log(0.5) + (35 - 20) / (50 - 20) * (log(1) - log(0.5)))
assert isclose(size, sqrt(0.5), abs_tol=1e-10)
print(f"D10 < 0.5 mm; D35 = {size:.12f} mm; D50 = [1,2] mm; D90 > 4 mm")
