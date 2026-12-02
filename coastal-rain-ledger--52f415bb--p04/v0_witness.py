"""Two possible coastlines give identical source measurements."""
from fractions import Fraction as Q
import json

def witness():
    source_area = Q(1)
    wet_area = source_area / 2
    targets = [source_area / 2] * 2
    uniform = [wet_area * t / source_area for t in targets]
    left = [wet_area, Q(0)]
    right = left[::-1]
    return {
        "area_units": "source-cell area; unit rain depth",
        "uniform": list(map(str, uniform)),
        "true_left": list(map(str, left)),
        "true_right": list(map(str, right)),
        "each_target_bounds": [str(max(0, wet_area + targets[0] - source_area)), str(min(wet_area, targets[0]))],
        "closure_error": str(sum(uniform) - sum(left)),
        "max_local_error_per_full_target": str(max(abs(a-b)/t for a,b,t in zip(uniform,left,targets)))
    }

if __name__ == "__main__":
    print(json.dumps(witness(), indent=2))
