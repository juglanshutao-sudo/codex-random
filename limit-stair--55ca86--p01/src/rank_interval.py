"""Conservative population quantile intervals from interval-valued observations."""
from functools import lru_cache
import numpy as np
from scipy.stats import binom


@lru_cache(maxsize=512)
def ranks(n, p):
    """One-based order statistics, with ranks 0 and n+1 denoting support endpoints."""
    left = int(binom.ppf(.025, n, p))
    right = int(binom.isf(.025, n, p)) + 1
    lower_error = float(binom.cdf(left-1,n,p))
    upper_error = float(binom.sf(right-1,n,p))
    return left, right, 1-lower_error-upper_error


def rank_interval(stair, p, floor):
    n = int(stair.risk[0])
    left, right, coverage = ranks(n,p)
    values = stair.x[::-1]
    detections = stair.events[::-1]
    nondetects = stair.censored[::-1]
    total_nd = int(nondetects.sum())
    # Lower each nondetection to floor for the lower order statistic.
    if left == 0:
        lo, lo_source = float(floor), "no_lower_rank"
    elif left <= total_nd:
        lo, lo_source = float(floor), "completion_floor"
    else:
        j = int(np.searchsorted(np.cumsum(detections),left-total_nd))
        lo, lo_source = float(values[j]), "detected_order_statistic"
    # Raise each nondetection to its own strict limit for the upper supremum.
    if right > n:
        hi, hi_source, closed = None, "unbounded", False
    else:
        counts = np.cumsum(detections+nondetects)
        j = int(np.searchsorted(counts,right))
        hi = float(values[j])
        forced_strict = int(counts[j]-detections[j])
        closed = forced_strict < right
        if not closed:
            hi_source = "strict_reporting_limit"
        elif nondetects[j] and detections[j]:
            hi_source = "tied_report_limit_and_detection"
        else:
            hi_source = "detected_order_statistic"
    above = lo > floor
    kind = ("two_sided" if above else "lower_open") if hi is not None else (
            "upper_open" if above else "both_open")
    return dict(method="equal_tail_binomial_rank_completion",level=.95,ci95=[lo,hi],
                upper_closed=closed,ci_sources=[lo_source,hi_source],ci_type=kind,
                ranks=[left,right],complete_sample_coverage_lower_bound=coverage,
                lower_exceeds_floor=bool(above))
