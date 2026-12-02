"""Reverse Kaplan–Meier estimates on the concentration scale (strict nondetection)."""
from dataclasses import dataclass
from math import ceil
from statistics import NormalDist

import numpy as np

Z95 = NormalDist().inv_cdf(.975)


@dataclass
class Stair:
    x: np.ndarray        # unique reports, decreasing on the concentration axis
    risk: np.ndarray
    events: np.ndarray
    censored: np.ndarray
    f_left: np.ndarray   # F(x-) after detections at x
    f: np.ndarray        # F(x) before detections at x
    lower: np.ndarray    # limits for F(x-)
    upper: np.ndarray


def staircase(values, detected):
    values = np.asarray(values, dtype=float)
    detected = np.asarray(detected, dtype=bool)
    if values.ndim != 1 or not len(values) or values.shape != detected.shape or not np.isfinite(values).all():
        raise ValueError("expected equally long finite reports and detection flags")
    levels, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    events = np.bincount(inverse, weights=detected, minlength=len(levels)).astype(int)[::-1]
    counts = counts[::-1]
    risk = len(values) - np.r_[0, np.cumsum(counts[:-1])]
    remaining = risk - events
    after = np.cumprod(remaining.astype(np.longdouble) / risk).astype(float)
    before = np.r_[1., after[:-1]]
    greenwood = np.cumsum(np.divide(events, risk.astype(float) * remaining,
                                    out=np.zeros_like(after), where=remaining > 0))
    lower, upper = after.copy(), after.copy()
    interior = (after > 0) & (after < 1)
    logf = np.log(after[interior])
    se = np.sqrt(greenwood[interior]) / -logf
    # Work on the complementary log–log scale. Endpoints 0/1 retain their
    # plug-in limits, with sample extremes separately guarded in inversion.
    center = np.log(-logf)
    with np.errstate(over="ignore", under="ignore"):
        lower[interior] = np.exp(-np.exp(center + Z95 * se))
        upper[interior] = np.exp(-np.exp(center - Z95 * se))
    return Stair(levels[::-1], risk, events, counts-events, after, before, lower, upper)


def crossing(stair, curve, p):
    # First descending step strictly below p gives inf{x:F(x)>=p};
    # protect equality at population fractions represented in floating point.
    idx = np.flatnonzero(curve < p - 8 * np.finfo(float).eps * p)
    return float(stair.x[idx[0]]) if idx.size else None


def estimate(stair, p=.1, floor=0.):
    if not 0 < p < 1 or not np.isfinite(floor) or floor > stair.x[-1]:
        raise ValueError("p must be strictly between 0 and 1 and floor at or below reports")
    n = int(stair.risk[0])
    point = crossing(stair, stair.f_left, p)
    low = crossing(stair, stair.upper, p)
    high = crossing(stair, stair.lower, p)
    if (1-p)**n > .025:
        low = None
    lo_source = "band" if low is not None else "physical_floor"
    if p**n > .025:
        high, hi_source = None, "unbounded"
    elif high is None:
        high, hi_source = float(stair.x[-1]), "unresolved_tail_cap"
    else:
        hi_source = "band"
    return {"point": point, "point_status": "estimated" if point is not None else "bounded",
            "point_bounds": [point, point] if point is not None else [floor, float(stair.x[-1])],
            "tail_mass": float(stair.f_left[-1]), "tail_cap": float(stair.x[-1]),
            "ci95": [floor if low is None else low, high],
            "ci_sources": [lo_source, hi_source],
            "ci_type": ("two_sided" if low is not None else "lower_open") if high is not None
                       else ("upper_open" if low is not None else "both_open")}


def completion(values, detected, p, floor):
    """Sharp finite-sample infimum/supremum and attainment of upper bound."""
    x = np.asarray(values)
    d = np.asarray(detected)
    k = ceil(p*len(x) - 8*np.finfo(float).eps * max(1., p*len(x)))
    k = max(1, k)
    lower = float(np.partition(np.where(d, x, floor), k-1)[k-1])
    upper = float(np.partition(x, k-1)[k-1])
    forced_below = (x < upper) | ((x == upper) & ~d)
    return {"rank": k, "bounds": [lower, upper],
            "upper_attained": bool(forced_below.sum() < k)}
