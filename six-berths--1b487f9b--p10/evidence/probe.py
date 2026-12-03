"""Pre-composition two-tongue contact test; dimensionless envelopes."""
import math

dt = 0.001
free = target = other = 1.
for i in range(1000):
    free *= math.exp(-dt / 1.4)
    target *= math.exp(-dt / 1.4 - (16 * dt if 200 <= i < 550 else 0))
    other *= math.exp(-dt / 1.4)
    if i in (199, 549, 550, 999):
        print(i + 1, round(20 * math.log10(target/free), 3), round(other-free, 8))
assert math.isclose(other, free)
assert 20 * math.log10(target/free) < -24
