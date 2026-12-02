"""V0 independent binary-capacity likelihood probe."""
import math
from scipy.optimize import minimize_scalar
from scipy.stats import poisson


def objective(rate):
    return -(4 * poisson.logpmf(0, rate) + 6 * poisson.logsf(0, rate))


if __name__ == "__main__":
    print("observed", 0.6)
    print("analytic", -math.log(0.4))
    print("scalar_mle", minimize_scalar(objective, bounds=(0.01, 5), method="bounded").x)
    print("extreme_logsf_999_at_1", poisson.logsf(999, 1))
