"""Independent numerical quadrature against the event time predicted by Interval."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timing import Interval

profiles = [[1, 1], [1, 3], [3, 1], [0.1, 1, 4, 0.2]]
rows = []
for weights in profiles:
    interval = Interval(weights)
    target = 0.5
    t = interval.time(target)

    def speed(u):
        x = u * (len(weights) - 1)
        i = min(int(x), len(weights) - 2)
        return weights[i] + (x - i) * (weights[i + 1] - weights[i])

    def quadrature(end):
        return end / 30000 * sum(speed((k + 0.5) * end / 30000) for k in range(30000))

    recovered = quadrature(t) / quadrature(1)
    assert abs(recovered - target) < 1e-8
    assert interval.time(0) == 0 and math.isclose(interval.time(1), 1)
    rows.append(dict(weights=weights, beat_fraction=target, time_fraction=t,
                     independently_integrated_phase=recovered))
assert math.isclose(rows[1]["time_fraction"], (math.sqrt(5) - 1) / 2)
print(json.dumps(rows, indent=2))
