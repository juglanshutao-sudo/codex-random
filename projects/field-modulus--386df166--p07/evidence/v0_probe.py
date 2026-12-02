"""Mechanism spike, run with python3 evidence/v0_probe.py."""
import math

x, y, z, reported = 29742.30, -3828.50, 35710.80, 46631.70
magnitude = math.hypot(x, y, z)
print(f"KAK 2015-03-17T00:00 vector={magnitude:.6f} difference={magnitude-reported:.6f}")
h, declination_min = 3, 5400
theta = math.radians(declination_min / 60)
assert math.isclose(h * math.sin(theta), 3)
assert math.hypot(h * math.cos(theta), h * math.sin(theta), 4) == 5
print("5400 arcmin points east; H=3 Z=4 gives vector F=5")
