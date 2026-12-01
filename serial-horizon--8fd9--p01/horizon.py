"""Exact inference for a simple random sample from labels 1..N."""
from fractions import Fraction
from math import comb


def estimate(maximum, k):
    if type(k) is not int or type(maximum) is not int or not 1 <= k <= maximum:
        raise ValueError("require positive integer k <= maximum")
    return Fraction((k + 1) * maximum - k, k)


def upper_bound(maximum, k, confidence=Fraction(19, 20)):
    """Largest N >= maximum retained by the exact lower-tail test."""
    estimate(maximum, k)
    if not 0 < confidence < 1 or not isinstance(confidence, Fraction):
        raise ValueError("confidence must be a fraction strictly between 0 and 1")
    alpha = 1 - confidence
    numerator = comb(maximum, k) * alpha.denominator

    def retained(n):
        return numerator > comb(n, k) * alpha.numerator

    low = maximum
    high = 2 * low
    while retained(high):
        low, high = high, 2 * high
    while high - low > 1:
        mid = (low + high) // 2
        if retained(mid):
            low = mid
        else:
            high = mid
    return low


def infer(labels, confidence=Fraction(19, 20)):
    labels = list(labels)
    if not labels or any(type(x) is not int or x < 1 for x in labels):
        raise ValueError("provide at least one positive integer label")
    if len(set(labels)) != len(labels):
        raise ValueError("repeated label is incompatible with sampling without replacement")
    m, k = max(labels), len(labels)
    return {
        "k": k,
        "observed_max": m,
        "unbiased_endpoint": str(estimate(m, k)),
        "confidence": str(confidence),
        "endpoint_interval": [m, upper_bound(m, k, confidence)],
        "assumptions": "fixed sample size; equally likely subsets; consecutive labels 1..N",
    }
