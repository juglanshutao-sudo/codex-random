"""Rigorous rational enclosures of the seven analytic reference integrals."""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
import math

# All endpoints of the atan series enclosures are integers in units of 2^-192.
SCALE = 1 << 192


def ceil_ratio(n, d):
    return -(-n // d)


def atan_small(x):
    """Enclose atan(x) for 0 <= x <= 1/2 by outward-rounded alternating terms."""
    p, q = x.as_integer_ratio()
    lo = p*SCALE // q
    hi = ceil_ratio(p*SCALE, q)
    square_n, square_d = p*p, q*q
    total_lo = total_hi = 0
    odd, positive = 1, True
    while hi > 2:
        term_lo, term_hi = lo//odd, ceil_ratio(hi, odd)
        if positive:
            total_lo += term_lo
            total_hi += term_hi
        else:
            total_lo -= term_hi
            total_hi -= term_lo
        lo = lo*square_n // square_d
        hi = ceil_ratio(hi*square_n, square_d)
        odd += 2
        positive = not positive
    # Alternating-series remainder has the sign of its first omitted term.
    remainder = ceil_ratio(hi, odd)
    if positive:
        total_hi += remainder
    else:
        total_lo -= remainder
    return F(total_lo, SCALE), F(total_hi, SCALE)


@lru_cache(maxsize=1)
def quarter_pi():
    a,b = atan_small(F(1,5))
    c,d = atan_small(F(1,239))
    return 4*a-d, 4*b-c


def atan_bounds(x):
    if x > 1:
        a,b = quarter_pi()
        c,d = atan_bounds(1/x)
        return 2*a-d, 2*b-c
    if x > F(1,2):
        a,b = quarter_pi()
        c,d = atan_small((1-x)/(1+x))
        return a-d, b-c
    return atan_small(x)


def outward(x, up):
    """Convert a rational enclosure endpoint to binary64 without narrowing it."""
    rounded = float(x)
    if (up and rounded < x) or (not up and rounded > x):
        return math.nextafter(rounded, math.inf if up else -math.inf)
    return rounded


@dataclass(frozen=True)
class Reference:
    lower: F
    upper: F

    def value(self):
        return float((self.lower+self.upper)/2)

    def error(self, estimate, tol):
        x = F(estimate)
        lower = max(F(0), self.lower-x, x-self.upper)
        upper = max(abs(self.lower-x), abs(self.upper-x))
        target = True if upper <= tol else False if lower > tol else None
        return dict(abs_error=float(abs(x-(self.lower+self.upper)/2)),
                    error_lower=outward(lower, False), error_upper=outward(upper, True),
                    target=target)


@lru_cache(maxsize=256)
def analytic_reference(family, alpha, center, width):
    if family == "peak":
        c, w = F(center), F(width)
        l0,l1 = atan_bounds(c/w)
        r0,r1 = atan_bounds((1-c)/w)
        return Reference(l0+r0, l1+r1)
    if family.endswith("power"):
        value = 1 / (1-F(alpha))
    else:
        value = F(1,6) if family == "polynomial" else F(1)
    return Reference(value, value)
