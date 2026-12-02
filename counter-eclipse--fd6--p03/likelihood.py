"""Finite stationary count likelihood for a prolongable detector, tau=1.

The diagnostic assumes the two registered incident fluxes are the only
possibilities, with equal prior weight. Acquiring the filter is costless.
"""
from decimal import Decimal, localcontext
import math

D = Decimal
MASS_TOLERANCE = D("1e-75")


def count_pmf(rate, duration):
    """Distribution of detected counts from the normalized *output* rate.

    Positive-order joint product densities are r**k on configurations with
    gaps >= 1, and zero elsewhere. Translate the resulting factorial-moment
    polynomial from (z-1) to z to recover its probability coefficients.
    """
    rate, duration = D(str(rate)), D(str(duration))
    with localcontext() as ctx:
        ctx.prec = 110
        peak = D(-1).exp()
    if not rate.is_finite() or not 0 <= rate <= peak:
        raise ValueError("normalized output rate must lie between zero and 1/e")
    if not duration.is_finite() or not 0 <= duration <= 2000:
        raise ValueError("finite count diagnostic supports durations from 0 to 2000 dead times")
    degree = math.ceil(duration)
    with localcontext() as ctx:
        # Sum of absolute binomial-transform terms <= exp(2*r*T).
        # Budget enough digits for that worst-case amplification plus guards.
        ctx.prec = 96 + math.ceil(2 * float(rate*duration) / math.log(10))
        coefficients = [D(1)]
        factorial = 1
        for k in range(1, degree+1):
            factorial *= k
            coefficients.append((rate*(duration-k+1))**k / factorial)
        for start in range(degree-1, -1, -1):
            for j in range(start, degree):
                coefficients[j] -= coefficients[j+1]
        if min(coefficients) < -MASS_TOLERANCE:
            raise ArithmeticError("finite count mass lost precision")
        pmf = [max(D(0), p) for p in coefficients]
        if abs(sum(pmf)-1) > MASS_TOLERANCE:
            raise ArithmeticError("finite count masses do not sum to one")
        return pmf


def matched_rates(transmission):
    a = D(str(transmission))
    if not a.is_finite() or not 0 < a <= 1:
        raise ValueError("diagnostic transmission must be in (0, 1]")
    with localcontext() as ctx:
        ctx.prec = 110
        low = D(".5")
        target = low * (-low).exp()
        # Newton's method on the decreasing side of x*exp(-x).
        high = D("1.8")
        for _ in range(12):
            high -= (high*(-high).exp() - target) / ((1-high)*(-high).exp())
        if a == 1:
            return target, target
        return tuple(a*x*(-a*x).exp() for x in (low, high))


def risk(low_pmf, high_pmf):
    """Equal-prior wrong-hypothesis probability for the optimal count rule."""
    return sum(min(p,q) for p,q in zip(low_pmf, high_pmf)) / 2


def design(duration, transmission, open_fraction=D(".5")):
    t, fraction = D(str(duration)), D(str(open_fraction))
    if not t.is_finite() or not 0 < t <= 2000:
        raise ValueError("duration must be positive and at most 2000 dead times")
    if not fraction.is_finite() or not 0 <= fraction <= 1:
        raise ValueError("open fraction must be in [0, 1]")
    low, high = matched_rates(transmission)
    result = {"duration":float(t), "transmission":float(transmission),
              "open_fraction":float(fraction), "open_only_risk":.5}
    for label, exposure_time in (("filtered_only_risk", t), ("split_risk", t*(1-fraction))):
        low_pmf = count_pmf(low, exposure_time)
        high_pmf = count_pmf(high, exposure_time)
        result[label] = float(risk(low_pmf, high_pmf))
    return result
