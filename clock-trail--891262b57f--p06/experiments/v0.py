"""Small preregistered arithmetic counterexamples, independent of the V1 CLI."""
import json
from math import isclose

# Two synchronization photographs. Camera seconds are measured since noon.
cam = (0, 3600)
utc = (-3, 3598)
probe = 1800
fixed = probe + (utc[0] - cam[0])
adjusted = utc[0] + (probe - cam[0]) * (utc[1] - utc[0]) / (cam[1] - cam[0])
west, east = 179, -179
bad_mid = (west + east) / 2
short_mid = (west + (((east - west + 180) % 360) - 180) / 2 + 180) % 360 - 180
segments = [[0, 20], [40, 60], [45, 55]]
coverage = {str(t): sum(min(s) <= t <= max(s) for s in segments) for t in (10, 30, 50)}
assert isclose(adjusted, 1797.5) and fixed == 1797
assert abs(short_mid) == 180 and bad_mid == 0
assert coverage == {"10": 1, "30": 0, "50": 2}
print(json.dumps(dict(fixed_s=fixed, linear_s=adjusted, naive_mid_lon=bad_mid,
                      short_mid_lon=short_mid, candidate_counts=coverage), indent=2))
