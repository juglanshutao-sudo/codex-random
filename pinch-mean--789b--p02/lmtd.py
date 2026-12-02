"""Stable logarithmic mean of two resolved, positive terminal differences."""
import math


def logmean(a, b):
    if not all(math.isfinite(t) and t > 0 for t in (a, b)):
        raise ValueError("Terminal differences must be finite and strictly positive.")
    low, high = sorted((a, b))
    if low == high:
        return low
    difference = high - low
    if difference <= low:
        return difference / math.log1p(difference / low)
    return difference / (math.log(high) - math.log(low))
