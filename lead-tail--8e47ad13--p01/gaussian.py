"""Certify integer normal quantiles with rational comparisons (no floating-point ceiling)."""
from fractions import Fraction
from functools import lru_cache
from math import ceil, isqrt


def atan_bounds(inv, terms):
    """Alternating series for atan(1/inv), enclosed by consecutive sums."""
    x = Fraction(1, inv)
    power = x
    total = Fraction()
    for n in range(terms):
        total += power / (2*n+1)
        power *= -x*x
    next_sum = total + power / (2*terms+1)
    return min(total, next_sum), max(total, next_sum)


@lru_cache(maxsize=16)
def pi_bounds(terms):
    a, b = atan_bounds(5, terms)
    c, d = atan_bounds(239, terms)
    return 16*a - 4*d, 16*b - 4*c


def exceeds_central_mass(square_z, delta):
    """Compare Phi(|z|)-1/2 with positive rational delta using certified bounds."""
    tail = Fraction(1, 2) - delta
    bits = tail.denominator.bit_length() - tail.numerator.bit_length() + 2
    # Gaussian Chernoff bound exp(-z²/2) < 2^(-z²/2).
    if square_z >= 2 * bits:
        return True
    # Integral after substituting u=|z|v: |z| times integral_0^1 exp(-z²v²/2) dv.
    partial = Fraction()
    term = Fraction(1)
    scale = 2 * delta**2
    pi_terms = 8
    for n in range(4096):
        partial += term
        following = -term * square_z * (2*n+1) / (2*(n+1)*(2*n+3))
        if n % 4 == 0 and square_z <= 2*(n+1):
            lo, hi = sorted((partial, partial + following))
            pi_lo, pi_hi = pi_bounds(pi_terms)
            if lo > 0 and square_z * lo**2 > scale * pi_hi:
                return True
            if hi > 0 and square_z * hi**2 < scale * pi_lo:
                return False
            if n >= 2*pi_terms:
                pi_terms *= 2
        term = following
    raise ValueError("Gaussian comparison exceeds the 4096-term certification budget")


def normal_ceiling(mu, variance, target):
    """Smallest nonnegative integer with the requested moment-normal CDF."""
    half = Fraction(1, 2)
    if variance == 0 or target == half:
        return ceil(mu)

    def reaches(stock):
        offset = stock - mu
        if target > half and offset <= 0:
            return False
        if target < half and offset >= 0:
            return True
        larger = exceeds_central_mass(offset**2 / variance, abs(target-half))
        return larger if target > half else not larger

    if target < half:
        hi = ceil(mu)
    else:
        tail = 1 - target
        bits = tail.denominator.bit_length() - tail.numerator.bit_length() + 2
        hi = ceil(mu) + isqrt(ceil(2*bits*variance)) + 1
    lo = -1
    while hi - lo > 1:
        mid = (hi + lo) // 2
        if reaches(mid):
            hi = mid
        else:
            lo = mid
    return hi
