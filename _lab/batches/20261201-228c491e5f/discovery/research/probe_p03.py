"""One storm, one homogeneous soil. Compare left-end capacities to event integration."""
import json
import math

k, a, rain, duration = 5.0, 30.0, 20.0, 2.0
fp = k*a/(rain-k)
tp = fp/rain
lo, hi = fp, rain*duration
for _ in range(80):
    mid = (lo+hi)/2
    elapsed = ((mid-fp) - a*math.log1p((mid-fp)/(fp+a))) / k
    if elapsed < duration-tp:
        lo = mid
    else:
        hi = mid
reference = (lo+hi)/2
rows = []
for steps in (3, 8, 32):
    f = 0.0
    dt = duration/steps
    for _ in range(steps):
        capacity = k*(1 + a/f) if f else math.inf
        f += min(rain, capacity)*dt
    rows.append({"steps": steps, "infiltration_mm": f, "excess_mm": rain*duration-f, "bias_mm": f-reference})
print(json.dumps({"K_mm_h": k, "suction_times_deficit_mm": a, "rain_mm_h": rain, "duration_h": duration,
                  "ponding_h": tp, "reference_infiltration_mm": reference, "explicit_runs": rows}, indent=2))
