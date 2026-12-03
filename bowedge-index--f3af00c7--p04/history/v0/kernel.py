"""V0: independently check geometrical and ideal-fold stationary points."""
import math
from scipy.integrate import quad
from scipy.optimize import minimize_scalar


def numerical_edge(n):
    def radius(b):
        return math.degrees(4 * math.asin(b / n) - 2 * math.asin(b))
    return minimize_scalar(lambda b: -radius(b), bounds=(0, 1), method="bounded",
                           options={"xatol": 1e-14})


def folded_density(inward):
    # At u=t² the u^-1/2 singularity disappears, leaving a smooth integrand.
    return quad(lambda t: 2 * math.exp(-0.5 * (t*t - inward)**2), 0, 6)[0]


if __name__ == "__main__":
    n = 4/3
    edge = numerical_edge(n)
    stationary = math.sqrt((4 - n*n)/3)
    shift = minimize_scalar(lambda z: -folded_density(z), bounds=(0, 2),
                            method="bounded").x
    print(f"b_numeric={edge.x:.10f} b_analytic={stationary:.10f}")
    print(f"antisolar_angle_deg={-edge.fun:.8f} c_numeric={shift:.8f}")
    assert abs(edge.x - stationary) < 1e-7
    assert 41.9 < -edge.fun < 42.1 and 0.7 < shift < 0.8
