"""Disk overlap experiments; methods accept binary64 lengths."""
import math
from fractions import Fraction
from functools import lru_cache

import mpmath as mp


METHODS = ("acos", "atan2", "series")


def segment(t, use_series):
    """Unit-radius area of the segment cut by a chord with half-angle t."""
    if not use_series or t >= 0.125:
        return t - math.sin(t) * math.cos(t)
    # t - sin(2t)/2. Degree 15 leaves relative remainder < 1e-20 at 1/8.
    x = t*t
    coeff = 0.0
    for j in range(7, 0, -1):
        coeff = (-1)**(j+1) * 4**j / math.factorial(2*j+1) + x*coeff
    return t*x*coeff


def area(R, r, d, method="series"):
    """Area, in squared length units. Accuracy is benchmarked in the README."""
    if method not in METHODS:
        raise ValueError("unknown method")
    if not all(math.isfinite(x) for x in (R, r, d)) or min(R, r) <= 0 or d < 0:
        raise ValueError("半径须为有限正数，中心距须为有限非负数")
    R, r = sorted((R, r), reverse=True)
    # Subtract the larger terms first to classify the exact binary64 inputs.
    if d >= R and d-R >= r:
        return 0.0
    if math.fsum((R, -r, -d)) >= 0:
        return math.pi*r*r
    # Exact power-of-two scaling; a common step for all three methods.
    exp = math.frexp(R)[1] - 1
    R, r, d = [math.ldexp(x, -exp) for x in (R, r, d)]
    if method == "acos":
        # Standard sector-minus-kite formula. Clamp acos inputs for roundoff;
        # keep negative areas visible because they diagnose cancellation.
        def angle(num, den):
            return math.acos(min(1., max(-1., num/den)))
        t1 = angle(d*d + R*R - r*r, 2*d*R)
        t2 = angle(d*d + r*r - R*R, 2*d*r)
        prod = (-d+R+r) * (d+R-r) * (d-R+r) * (d+R+r)
        value = R*R*t1 + r*r*t2 - .5*math.sqrt(max(0., prod))
    else:
        a, b, c = sorted((d, R, r), reverse=True)
        twice_kite = math.sqrt((a+(b+c))*(c-(a-b))*(c+(a-b))*(a+(b-c)))
        t1 = math.atan2(twice_kite, d*d + (R-r)*(R+r))
        t2 = math.atan2(twice_kite, (d-R)*(d+R) + r*r)
        use_series = method == "series"
        value = R*R*segment(t1, use_series) + r*r*segment(t2, use_series)
    return math.ldexp(value, 2*exp)


def mp_exact(q):
    q = Fraction(q)
    return mp.mpf(q.numerator) / q.denominator


@lru_cache(maxsize=2048)
def _unit_reference(radius, separation, digits):
    """Independent vertical slices, evaluated in units of the larger radius."""
    with mp.workdps(digits):
        r, d = mp_exact(radius), mp_exact(separation)
        if separation >= 1 + radius:
            return mp.mpf(0)
        if separation <= 1 - radius:
            return mp.pi*r*r
        g = 1+r-d
        split = (2*r-g)/(2*d)
        # u measures distance from the right edge in units of penetration g.
        left = mp.quad(lambda u: mp.sqrt(g*u*(2-g*u)), [0, split])
        right = mp.quad(lambda u: mp.sqrt(g*(1-u)*(2*r-g*(1-u))), [split, 1])
        return 2*g*(left + right)


def reference(R, r, d, digits=100):
    R, r = sorted((Fraction(R), Fraction(r)), reverse=True)
    d = Fraction(d)
    with mp.workdps(digits):
        return _unit_reference(r/R, d/R, digits) * mp_exact(R)**2
