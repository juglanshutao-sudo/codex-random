"""V0 experiment: midpoint-only subdivision misses a full-contrast S curve."""
import json
import math


def sine(t):
    return (1 - math.cos(math.pi * t)) / 2


midpoint_delta = abs(sine(0.5) - 0.5) * 255
quarter_delta = abs(sine(0.25) - 0.25) * 255
assert midpoint_delta < 0.000001 and quarter_delta > 26
print(json.dumps({"midpoint_error_in_codes": midpoint_delta,
                  "quarter_error_in_codes": quarter_delta}, indent=2))
