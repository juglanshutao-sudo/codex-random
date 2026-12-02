"""Small independent test of the inversion risk: pool a reversal, then invert."""
import json
from statistics import mean

k = [0, 25, 50, 75, 100]
observed = [95, 70, 47, 49, 12]
pooled = mean(observed[2:4])
curve = [95, 70, pooled, pooled, 12]
solutions = [i for i in range(101) if 50 <= i <= 75 and curve[2] == pooled]
assert len(solutions) == 26 and pooled == 48
print(json.dumps({"nominal_K": k, "measured_Lstar": observed, "projected": curve,
                  "target_Lstar": pooled, "valid_integer_settings": len(solutions),
                  "continuous_interval_K": [min(solutions), max(solutions)]}, indent=2))
