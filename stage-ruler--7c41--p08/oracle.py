"""V0 numerical experiment. SciPy is optional and used only by this check."""
import math

import scipy
from scipy.stats import linregress


def run():
    positions = [0, 10, 20, 30, 40]
    observations = [[13.2, 33.1, 53.0, 73.2, 92.9], [20.8, 50.9, 81.0, 110.9, 141.1]]
    fits = [linregress(positions, observed) for observed in observations]
    slopes = [fit.slope for fit in fits]
    scales = [1 / abs(slope) for slope in slopes]
    delta = [60, 120]

    def length(slopes):
        return math.hypot(*(d / b for d, b in zip(delta, slopes)))

    distance = length(slopes)
    contributions = []
    numeric = []
    for i, fit in enumerate(fits):
        analytic = delta[i] ** 2 * scales[i] / distance * fit.stderr / fit.slope ** 2
        step = abs(fit.slope) * 1e-5
        above, below = slopes.copy(), slopes.copy()
        above[i] += step
        below[i] -= step
        numeric.append(abs(length(above) - length(below)) / (2 * step) * fit.stderr)
        contributions.append(analytic)
    analytic_u, fd_u = math.hypot(*contributions), math.hypot(*numeric)
    assert math.isclose(analytic_u, fd_u, rel_tol=1e-8)
    assert abs(distance - 49.98135732804786) < 1e-9
    print("SciPy", scipy.__version__, "with controlled synthetic marking scatter")
    print("slopes px/um =", *slopes, "scales um/px =", *scales)
    print("length um =", distance, "fit-only u um =", analytic_u, "finite-difference u um =", fd_u)
    return distance, analytic_u


if __name__ == "__main__":
    run()
