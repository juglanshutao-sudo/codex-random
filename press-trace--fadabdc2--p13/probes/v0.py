"""Two centers exchange lanes between counts. Work in exact rational metres."""
from fractions import Fraction as F
import json


def positions(count):
    return (count - 1, 2), (5 - (count - 1), 2)


# A = t-1, B = 6-t; solve A=B before comparing with the sampled test.
meet = F(7, 2)
a, b = positions(meet)
integer_distances = [abs(positions(t)[0][0] - positions(t)[1][0]) for t in range(1, 7)]
assert a == b and a[0] == F(5, 2)
assert min(integer_distances) == 1
print(json.dumps({"counts": list(range(1, 7)), "whole_count_distances_m": integer_distances,
                  "threshold_m": 0.75, "whole_count_flags": 0, "continuous_min_m": 0,
                  "touch_count": float(meet), "stage_xy": list(map(float, a))}, indent=2))
