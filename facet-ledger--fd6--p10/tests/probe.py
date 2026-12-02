"""Analytic corner truncation. Run from project root with PYTHONPATH=."""
import json
from math import sqrt
from geometry import area, audit, blank, clip, unit

faces, planes = blank([1, 1, 1])
n, d = unit((1, 1, 1)), 0.9/sqrt(3)  # translated from [0,1]^3 to a centered cube
faces, event = clip(faces, planes, "corner", n, d)
planes["corner"] = n, d
result = audit(faces, planes, 1)
actual_area = area(faces["corner"])
assert abs(result["volume"] - 0.964) < 1e-12
assert abs(actual_area - 0.18*sqrt(3)) < 1e-12
print(json.dumps(dict(event=event, cap_area=actual_area, **result), indent=2))
