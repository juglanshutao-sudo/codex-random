"""Write V0 measurements and enforce registered numerical tolerances."""
import csv
import sys

import numpy as np
from scipy.optimize import brentq

from inverse import box, half_crossing, impulse
from slab import finite_volume


def run(stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["experiment", "width_Fo", "cells", "max_step_Fo", "half_Fo",
                     "half_error_vs_oracle", "max_curve_error", "max_heat_error"])
    t = np.unique(np.r_[np.arange(0, .501, .002), .0173, .0346])
    for width in [0, .0346]:
        half = brentq(lambda x: box(np.array([x]), width)[0]-.5, .05, .4)
        assert width or round(half, 4) == .1388
        reference = box(t, width)
        for label, settings in [
            ("space", [(16, .00002), (32, .00002), (64, .00002)]),
            ("time", [(128, .0012), (128, .0006), (128, .0003)])]:
            errors = []
            for cells, step in settings:
                rear, heat, expected = finite_volume(t, width, cells, step)
                crossing = half_crossing(t, rear)
                error = np.max(abs(rear-reference))
                energy = np.max(abs(heat-expected))
                writer.writerow([label, width, cells, step, crossing, crossing-half, error, energy])
                errors.append(error)
                assert energy < 1e-8
            assert errors[2] < errors[1] < errors[0]
            if not width:
                assert abs(crossing-.1388) < .0005


if __name__ == "__main__":
    run(sys.stdout)

