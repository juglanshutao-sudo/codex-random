"""Inverse-transform sampling of a discrete measure on ordered particles."""
import math
from itertools import accumulate

import numpy as np

METHODS = ("multinomial", "stratified", "systematic")


def ancestor_indices(weights, uniforms, method):
    """Return ancestors in input-index order. Rows of uniforms are replicates."""
    weights = np.asarray(weights, dtype=float)
    uniforms = np.asarray(uniforms, dtype=float)
    n = weights.size
    if weights.ndim != 1 or n == 0 or not np.all(np.isfinite(weights)) or np.any(weights < 0):
        raise ValueError("weights must be a nonempty finite, nonnegative vector")
    if uniforms.ndim not in (1, 2) or uniforms.shape[-1] != n:
        raise ValueError("provide one uniform per offspring in each replicate")
    if not np.all((uniforms >= 0) & (uniforms < 1)):
        raise ValueError("uniforms must lie in [0, 1)")
    if weights.max() == 0:
        raise ValueError("at least one weight must be positive")
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")

    # The inputs are binary rationals. A common power-of-two denominator
    # converts every mass into an exact integer, including subnormal weights.
    ratios = [float(w).as_integer_ratio() for w in weights]
    denominator = max(d for _, d in ratios)
    masses = [num * (denominator // den) for num, den in ratios]
    ends = list(accumulate(masses))
    total = ends[-1]
    if method == "multinomial":
        boundaries = [_fraction_ceiling(end, total) for end in ends]
        return np.searchsorted(boundaries, np.sort(uniforms, axis=-1), side="right")

    # Keep each cut and point as (integer stratum, relative offset). Adding
    # a tiny offset to a large integer can erase the side of an interior cut.
    dtype = np.dtype([("stratum", np.intp), ("offset", np.float64)])
    cuts = np.empty(n, dtype=dtype)
    for i, end in enumerate(ends):
        stratum, numerator = divmod(n * end, total)
        cuts[i] = (stratum, _fraction_ceiling(numerator, total))
    points = np.empty(uniforms.shape, dtype=dtype)
    points["stratum"] = np.arange(n)
    points["offset"] = uniforms if method == "stratified" else uniforms[..., :1]
    return np.searchsorted(cuts, points, side="right")


def _fraction_ceiling(numerator, denominator):
    """Smallest binary64 >= the exact rational cutoff for half-open cells."""
    nearest = numerator / denominator
    num, den = nearest.as_integer_ratio()
    if num * denominator < numerator * den:
        return math.nextafter(nearest, math.inf)
    return nearest
