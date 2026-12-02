"""Independent energy quadrature, full-cycle checks and early-stall prediction."""
import math
import sys

from physics import crossing_fraction, measure, period, rk4
from saddle import DENOMINATORS, EXPONENTS, write_csv


def quadrature_period(gap):
    """Integrate K directly, using z = log(tan(phi)) to spread out the endpoint."""
    c = math.sin(gap / 2)
    lo, hi = -46.0, -math.log(c) + 46.0
    n = 2*math.ceil((hi - lo) / 0.08)
    dz = (hi - lo) / n

    def integrand(z):
        t = math.exp(z)
        return (t / math.hypot(1, t)) / math.hypot(1, c*t)

    odd = math.fsum(integrand(lo + j*dz) for j in range(1, n, 2))
    even = math.fsum(integrand(lo + j*dz) for j in range(2, n, 2))
    return 4 * dz / 3 * (integrand(lo) + 4*odd + 2*even + integrand(hi))


def full_cycle(gap, h):
    """Independent of quarter-period symmetry; use consecutive descending zeros."""
    x, v = math.pi - gap, 0.0
    crossings = []
    for i in range(math.ceil(100 / h)):
        xn, vn = rk4(x, v, h, -1)
        if x > 0 >= xn:
            s = crossing_fraction(-x, -xn, -h*v, -h*vn)
            crossings.append((i + s)*h)
            if len(crossings) == 2:
                return crossings[1] - crossings[0]
        x, v = xn, vn
    raise ArithmeticError("did not find two downward crossings by time 100")


def predicted_motion_step(theta, h):
    # As long as the angle is frozen the velocity increments accumulate. RK4
    # gives |dx_i| approximately h^2 |sin(theta)| (i-1/2) on its ith full step.
    down_spacing = theta - math.nextafter(theta, -math.inf)
    return math.ceil(0.5 + down_spacing / (2*h*h*abs(math.sin(theta))))


def stall_rows():
    for j in EXPONENTS:
        gap = 10.0 ** -j
        for denom in DENOMINATORS:
            h = 1/denom
            r = measure(gap, h, "angle")
            predicted = predicted_motion_step(r.initial_position, h)
            yield {"gap_rad": gap, "step": h, "predicted_first": predicted,
                   "measured_first": r.first_motion_step, "observed_steps": r.steps,
                   "first_motion_censored": int(r.first_motion_step is None),
                   "total_stalls": r.stalled_steps, "period_status": r.status}


def extended_rows():
    """Extend only the horizon for the three censored cells."""
    for denom in (64, 128, 256):
        r = measure(1e-16, 1/denom, "angle", horizon=640)
        yield {"gap_rad": 1e-16, "step": 1/denom, "horizon": 640, "status": r.status,
               "predicted_first": predicted_motion_step(r.initial_position, 1/denom),
               "first_motion_step": r.first_motion_step, "steps": r.steps,
               "estimated_period": r.hermite, "target_period": period(1e-16)}


def oracle_rows():
    for gap in [10.0 ** -j for j in EXPONENTS] + [math.pi - 1e-5]:
        oracle = quadrature_period(gap)
        agm = period(gap)
        yield {"gap_rad": gap, "agm": agm, "quadrature": oracle,
               "rel_difference": abs(oracle-agm)/oracle}


def full_rows():
    for gap in (0.1, 0.5, 1.0):
        for denom in (32, 128, 256):
            h = 1/denom
            cycle = full_cycle(gap, h)
            quarter4 = measure(gap, h, "angle").hermite
            yield {"gap_rad": gap, "step": h, "full_from_crossings": cycle,
                   "quarter_x4": quarter4, "agm": period(gap),
                   "rel_difference": abs(cycle-quarter4)/cycle}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=("stall", "oracle", "full", "extended"))
    funcs = {"stall": stall_rows, "oracle": oracle_rows, "full": full_rows, "extended": extended_rows}
    write_csv(funcs[parser.parse_args().experiment](), sys.stdout)
