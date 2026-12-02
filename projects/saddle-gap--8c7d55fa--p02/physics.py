"""Deterministic binary64 first-passage measurements for an ideal pendulum."""
import math
from dataclasses import dataclass
from decimal import Decimal, localcontext


# True mathematical pi truncated after 75 decimal places. Enough to recover the
# gap between any binary64 input angle in the study and the mathematical saddle.
PI_DECIMAL = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286")
CHARTS = ("angle", "gap", "gap_matched")


def represented_gap(theta):
    with localcontext() as context:
        context.prec = 75
        return float(PI_DECIMAL - Decimal.from_float(theta))


def period(gap):
    """T in units sqrt(L/g); use the complementary modulus directly."""
    if gap == 0:
        return math.inf
    if not 0 < gap <= math.pi:
        raise ValueError("gap must lie between zero and pi")
    a, b = 1.0, math.sin(gap / 2)
    for _ in range(32):
        a, b = (a + b) / 2, math.sqrt(a * b)
        if abs(a - b) <= math.ulp(a):
            return math.tau / a
    raise ArithmeticError("AGM did not converge")


def rk4(x, v, h, sign):
    """One classical RK4 step for x'' = sign * sin(x)."""
    a1 = sign * math.sin(x)
    v2 = v + h * a1 / 2
    a2 = sign * math.sin(x + h * v / 2)
    v3 = v + h * a2 / 2
    a3 = sign * math.sin(x + h * v2 / 2)
    v4 = v + h * a3
    a4 = sign * math.sin(x + h * v3)
    return (x + h / 6 * (v + 2*v2 + 2*v3 + v4),
            v + h / 6 * (a1 + 2*a2 + 2*a3 + a4))


def crossing_fraction(left, right, dl, dr):
    """Upward zero inside a cubic Hermite step; derivatives are w.r.t. s."""
    if not left < 0 <= right:
        raise ValueError("event is not bracketed in the requested direction")
    if right == 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(55):
        s = (lo + hi) / 2
        r = 1 - s
        y = (1 + 2*s)*r*r*left + s*r*r*dl + s*s*(3 - 2*s)*right - s*s*r*dr
        if y < 0:
            lo = s
        else:
            hi = s
    return (lo + hi) / 2


@dataclass
class Passage:
    status: str
    release: float
    initial_position: float
    steps: int
    stalled_steps: int
    first_motion_step: int | None
    endpoint: float | None
    hermite: float | None


def measure(gap, step, chart, horizon=128.0):
    """Integrate whole steps ending at or before horizon (dimensionless time)."""
    if not 1e-24 <= gap < math.pi:
        raise ValueError("gap must be in [1e-24, pi); a zero gap stays upright")
    if not 0 < step <= 0.25 or not 0 < horizon <= 1000:
        raise ValueError("require 0 < step <= 0.25 and 0 < horizon <= 1000")
    if step < horizon / 2_000_000:
        raise ValueError("run exceeds two million steps; increase step or shorten horizon")
    if chart not in CHARTS:
        raise ValueError("unknown chart")
    theta = math.pi - gap
    release = gap if chart == "gap" else represented_gap(theta)
    if chart == "angle":
        x, target, direction = theta, 0.0, -1
    else:
        x, target, direction = release, math.pi, 1
    initial_position, v = x, 0.0
    first_motion, stalls = None, 0
    limit = math.floor(horizon / step)
    for i in range(1, limit + 1):
        xn, vn = rk4(x, v, step, direction)
        if x == xn and vn != v:
            stalls += 1
        if first_motion is None and x != xn:
            first_motion = i
        left, right = direction*(x - target), direction*(xn - target)
        if left < 0 <= right:
            s = crossing_fraction(left, right, direction*v*step, direction*vn*step)
            return Passage("crossed", release, initial_position, i, stalls, first_motion,
                           4*i*step, 4*((i - 1) + s)*step)
        x, v = xn, vn
    return Passage("horizon_reached", release, initial_position, limit, stalls,
                   first_motion, None, None)
