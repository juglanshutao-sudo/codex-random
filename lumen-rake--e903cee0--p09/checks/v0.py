"""Feasibility: independently integrate a coarse angular grid using exact ring areas."""
import json
import math

bands = [0, 7, 30, 74, 90, 153, 180]
zones = []
for a, b in zip(bands, bands[1:]):
    solid_angle = math.tau * (math.cos(math.radians(a)) - math.cos(math.radians(b)))
    zones.append({"from_deg": a, "to_deg": b, "lumens": 100 * solid_angle})
actual = sum(row["lumens"] for row in zones)
expected = 400 * math.pi
print(json.dumps({"constant_cd": 100, "zones": zones, "total": actual,
                  "oracle": expected, "error_lm": actual - expected}, indent=2))
assert abs(actual - expected) < 1e-9
