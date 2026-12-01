"""Integer timestamp constraints for two clocks with a constant offset."""
from dataclasses import dataclass
from fractions import Fraction


class InconsistentTrace(ValueError):
    """No constant offset satisfies the observations."""


@dataclass(frozen=True)
class Estimate:
    lower: int
    upper: int
    intersection: Fraction
    minimum_rtt: Fraction
    median_midpoint: Fraction


def exchange(t1, offset, forward, reverse, residence):
    t2 = t1 + forward + offset
    t3 = t2 + residence
    return (t1, t2, t3, t3 - offset + reverse)


def delays(row, offset):
    t1, t2, t3, t4 = row
    return t2 - offset - t1, t4 - (t3 - offset)


def estimate(rows):
    bounds = []
    for i, (t1, t2, t3, t4) in enumerate(rows, start=1):
        if t3 < t2 or t4 < t1:
            raise ValueError(f"row {i}: reversed timestamps on one clock")
        bounds.append((t3 - t4, t2 - t1))
    if not bounds:
        raise ValueError("trace contains no probes")
    lower = max(lo for lo, hi in bounds)
    upper = min(hi for lo, hi in bounds)
    if lower > upper:
        raise InconsistentTrace(f"empty feasible interval: lower {lower} exceeds upper {upper} us")
    shortest = min(bounds, key=lambda b: b[1]-b[0])
    # Doubled midpoints preserve integer ordering and handle sub-microsecond ties.
    double_centers = sorted(lo + hi for lo, hi in bounds)
    n = len(double_centers)
    median = Fraction(double_centers[(n-1)//2] + double_centers[n//2], 4)
    return Estimate(lower, upper, Fraction(lower+upper, 2), Fraction(sum(shortest), 2), median)
