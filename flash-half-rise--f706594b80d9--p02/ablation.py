"""Split the noiseless Parker bias into four additive percentage-point terms."""
import csv
import sys

import numpy as np
from scipy.optimize import brentq

from flash import record
from inverse import FO_HALF, box, half_crossing, normalize


def run(stream):
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["width_over_half", "sample_over_half", "continuous_onset_bias_pct",
                  "interpolation_pp", "finite_volume_pp", "normalization_pp", "total_bias_pct"])
    alpha = 10
    ideal = FO_HALF/alpha
    for w in (0, .10, .125, 1):
        width = w*ideal
        exact = brentq(lambda s: box(np.array([s*alpha]), width*alpha)[0]-.5, .1*ideal, (w+2)*ideal)
        for sample in (.05, .35):
            t, clean, _ = record(1, alpha, width, sample*ideal, 0, 0, 0)
            continuous = box(t*alpha, width*alpha)
            halves = np.array([exact, half_crossing(t, continuous), half_crossing(t, clean),
                               half_crossing(t, normalize(t, clean))])
            biases = (ideal/halves-1)*100
            out.writerow([w, sample, biases[0], *np.diff(biases), biases[-1]])


if __name__ == "__main__":
    run(sys.stdout)

