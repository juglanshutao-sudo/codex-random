"""Exact two-step Floquet classification for rational steps strictly inside (0,2)."""
from fractions import Fraction
from math import asinh, exp, sqrt


def floquet(u: Fraction, w: Fraction):
    if not (0 < u < 2 and 0 < w < 2):
        raise ValueError("both dimensionless steps ωh must lie strictly between 0 and 2")
    # Factor the distance to the negative band edge before converting to float.
    edge = (4-u*(u+w)) * (4-w*(u+w)) / 8
    half_trace = edge - 1
    if edge < 0:
        growth = 2 * asinh(sqrt(float(-edge/2)))
        label = "exponential"
    else:
        growth = 0.0
        # The unique scalar edge is (sqrt(2),sqrt(2)), outside rational input.
        label = "linear" if edge == 0 else "bounded"
    return half_trace, label, growth, exp(growth)
