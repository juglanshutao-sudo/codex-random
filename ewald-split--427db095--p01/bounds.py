"""Outward-rounded upper bounds on |delta M|, independent of the tabulated M."""
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
from fractions import Fraction
from functools import lru_cache

from lattice import shells

CONTROL = 24
UP = Context(prec=48, rounding=ROUND_CEILING)
DOWN = Context(prec=48, rounding=ROUND_FLOOR)
# Rational strict lower bounds for pi and sqrt(pi).
PI_LO = Fraction("3.14159265358979")
SQRT_PI_LO = Fraction("1.77245385090551")


def rounded_up(x):
    return UP.divide(Decimal(x.numerator), Decimal(x.denominator))


def exp_upper(x):
    """Decimal.exp is correctly nearest-rounded. Move up past its exact value."""
    return UP.next_plus(UP.exp(rounded_up(x)))


@lru_cache(maxsize=128)
def envelope(b, reciprocal):
    """Return grouped positive terms and the bound outside CONTROL."""
    beta = Fraction(b)
    if reciprocal:
        rate, factor = PI_LO**2/(4*beta**2), 4/PI_LO
    else:
        rate, factor = beta**2, 1/(beta*SQRT_PI_LO)
    with localcontext(UP):
        terms = [(n, rounded_up(factor*count/n)*exp_upper(-rate*n))
                 for n, count in shells(CONTROL) if not reciprocal or n % 8 == 3]
        # Euclidean annuli j < |v| <= j+1. At most (2j+3)^3 <= 125 j^3
        # points, each bounded by factor*exp(-rate*j^2)/j^2, j >= 1.
        j = CONTROL
        q = rounded_up(Fraction(j+1, j))*exp_upper(-rate*(2*j+1))
        first = rounded_up(125*factor*j)*exp_upper(-rate*j*j)
        remainder = first / DOWN.subtract(Decimal(1), q)
    return terms, remainder


@lru_cache(maxsize=1024)
def side_bound(b, radius, reciprocal):
    terms, beyond = envelope(b, reciprocal)
    last = Fraction(radius)**2
    with localcontext(UP):
        return sum((mass for n, mass in terms if n > last), start=beyond)


def tail_bounds(b, real, reciprocal):
    """Return real, reciprocal, and sum bounds; same input domain as evaluate."""
    r = side_bound(b, real, False)
    k = side_bound(b, reciprocal, True)
    return r, k, UP.add(r, k)
