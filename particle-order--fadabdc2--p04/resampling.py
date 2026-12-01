"""Inverse-transform sampling of a discrete measure on ordered particles."""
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
    cdf = np.cumsum(weights / weights.max())
    cdf /= cdf[-1]
    if method == "multinomial":
        points = np.sort(uniforms, axis=-1)
    elif method in ("stratified", "systematic"):
        offset = uniforms if method == "stratified" else uniforms[..., :1]
        points = (np.arange(n) + offset) / n
    else:
        raise ValueError(f"unknown method {method!r}")
    # The final stratum may round to exactly one in binary floating point.
    return np.searchsorted(cdf, np.minimum(points, np.nextafter(1., 0.)), side="right")
