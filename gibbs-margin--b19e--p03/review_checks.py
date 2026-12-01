"""Recreate the P03 V2 width and in-range ripple checks as JSON."""
import json

import numpy as np

from gibbs import METHODS, compare_with_resolution, pulse_coefficients, synthesize, weights


def run():
    resolutions = []
    for budget, points in [(14, 30), (31, 64)]:
        for method in METHODS:
            row = compare_with_resolution(1/3, budget, points, method)
            check = row["width_check"]
            assert check["threshold_availability_agrees"]
            assert abs(check["delta_from_requested_grid"]) > .003
            resolutions.append({"budget": budget, "method": method, "points": points,
                                "width": row["width"], "refinement": check})

    # Intermediate local peak bracketed by smaller samples (not a claim that
    # these sampled phases locate exact extrema).
    phase = np.array([4/11, .36548337220, .3675])
    c = pulse_coefficients(1/3, 31) * weights("fejer", 31)
    values = synthesize(1/3, c, phase)
    assert np.all((values > 0) & (values < 1))
    assert values[0] < values[1] > values[2]
    return {"custom_widths": resolutions, "fejer_in_range_ripple":
            {"duty": "1/3", "budget": 31, "phase": phase.tolist(), "value": values.tolist()}}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
