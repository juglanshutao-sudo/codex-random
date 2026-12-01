"""Small-sample Gini model and stable sorted gap sums."""
import math
import numpy as np

LAWS = {
    "LN05": ("lognormal", .5, 0.),
    "LN12": ("lognormal", 1.2, 0.),
    "P30": ("pareto", 3., 0.),
    "P125": ("pareto", 1.25, 0.),
    "Z50": ("lognormal", .7, .5),
    "Z85": ("lognormal", .7, .85),
}
METHODS = ("plugin", "scaled", "jackknife")


def truth(family, param, p):
    positive = 1/(2*param-1) if family == "pareto" else math.erf(param/2)
    return p + (1-p)*positive


def _prefix(values):
    """Include the empty sum, then one entry per prefix."""
    return np.pad(np.cumsum(values, axis=1), ((0,0),(1,0)))


def _suffix(values):
    return _prefix(values[:, ::-1])[:, ::-1]


def fraction(numerator, denominator):
    return np.divide(numerator, denominator, out=np.zeros_like(numerator), where=denominator != 0)


def _delete_estimates(samples):
    """One row per independent draw. The explicit zero convention is applied here.

    The study's primary comparison masks rows with fewer than 2 positives.
    Exact zeros for zero totals are also needed for unconditional sensitivity.
    """
    rows = np.asarray(samples, dtype=float)
    if rows.ndim != 2 or rows.shape[1] < 2 or not np.isfinite(rows).all() or (rows < 0).any():
        raise ValueError("provide rows of at least two finite, nonnegative observations")
    ordered = np.sort(rows, axis=1)
    # Scale each row to avoid overflow in pair totals.
    x = fraction(ordered, ordered[:, -1:])
    n = x.shape[1]
    i = np.arange(1, n)
    gap = np.diff(x, axis=1)
    unordered = (gap * (i * (n-i))).sum(axis=1)
    raw = fraction(unordered, n*x.sum(axis=1))
    # For deletion k, each gap's coefficient uses its remaining left and right counts.
    # Separate nonnegative sums preserve precision when the removed item dominates.
    left_gaps = gap * (i * (n-1-i))
    right_gaps = gap * ((i-1) * (n-i))
    gap_after = _prefix(left_gaps) + _suffix(right_gaps)
    mass_after = _prefix(x[:,:-1]) + _suffix(x[:,1:])
    deleted = fraction(gap_after, (n-1)*mass_after)
    # With an extreme dominant income the remaining values can become
    # subnormal at the full-row scale. Only its deletion loses that anchor.
    rescale = (ordered[:, -2] > 0) & (x[:, -2] < np.finfo(float).tiny)
    if rescale.any():
        survivors = ordered[rescale, :-1] / ordered[rescale, -2:-1]
        j = np.arange(1, n - 1)
        pair_sum = (np.diff(survivors, axis=1) * j * (n-1-j)).sum(axis=1)
        deleted[rescale, -1] = pair_sum / ((n-1)*survivors.sum(axis=1))
    return raw, deleted


def estimate(samples):
    raw, deleted = _delete_estimates(samples)
    n = deleted.shape[1]
    jackknife = n*raw - (n-1)*deleted.mean(axis=1)
    return np.column_stack((raw, raw*n/(n-1), jackknife))

def explain_deletions(values):
    """Attribute delete-one changes to original rows. A zero total has no ordinary Gini."""
    raw, deleted = _delete_estimates([values])
    n = len(values)
    positives = sum(value > 0 for value in values)
    result = [None] * n
    for rank, original in enumerate(np.argsort(values, kind="stable")):
        available = positives > int(values[original] > 0)
        without = float(deleted[0, rank]) if available else None
        result[original] = dict(row=int(original+1), income=float(values[original]),
                                gini_without=without,
                                change=float(without-raw[0]) if available else None,
                                pseudovalue=float(n*raw[0]-(n-1)*without) if available else None)
    return result
