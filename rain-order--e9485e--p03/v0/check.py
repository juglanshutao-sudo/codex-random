"""P03 feasibility probe. Single predetermined soil and a paired storm."""
from math import log1p

K = 3.302
A = 88.9 * 0.20
STORMS = {"early": [(25, 1), (2.5, 2)], "late": [(2.5, 2), (25, 1)]}


def advance(water, rate, hours):
    if rate <= K:
        return water + rate * hours
    pond = K * A / (rate - K)
    before = min(hours, max(0.0, (pond - water) / rate))
    water += before * rate
    remaining = hours - before
    if remaining == 0:
        return water
    low, high = 0.0, rate * remaining
    for _ in range(70):
        depth = (low + high) / 2
        time = (depth - A * log1p(depth / (water + A))) / K
        if time > remaining:
            high = depth
        else:
            low = depth
    return water + (low + high) / 2


def euler(storm, steps_per_hour):
    infiltration = 0.0
    for rate, hours in storm:
        for _ in range(hours * steps_per_hour):
            flux = min(rate, K * (1 + A / infiltration)) if infiltration else rate
            infiltration += flux / steps_per_hour
    return infiltration


reference = {}
for name, storm in STORMS.items():
    infiltration = 0.0
    for rate, hours in storm:
        infiltration = advance(infiltration, rate, hours)
    reference[name] = 30 - infiltration
    print(f"{name}: F={infiltration:.8f} mm; Q={reference[name]:.8f} mm")
    for steps_per_hour in (3600, 36000):
        error = euler(storm, steps_per_hour) - infiltration
        print(f"  Euler dt={3600/steps_per_hour:g} s, signed infiltration discrepancy={error:.8g} mm")
delta = reference["late"] - reference["early"]
print(f"late minus early={delta:.8f} mm; >=1 mm: {delta >= 1}")
