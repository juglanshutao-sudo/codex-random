"""Confidence sets for positive depth in a calibrated rectified pinhole model."""
from statistics import NormalDist
import numpy as np

Z95 = NormalDist().inv_cdf(.975)


def endpoints(observed, sigma, scale, method, step=0.0):
    """Return (lower, upper). NaN marks empty/withheld, inf an unbounded upper end.
    
    Zero lower endpoint denotes the open boundary of the positive-depth domain.
    scale is focal length (px) times baseline (units of desired depth).
    """
    d = np.asarray(observed, dtype=float)
    if (not np.isfinite(d).all() or not np.isfinite([sigma, scale, step]).all()
            or min(sigma, scale) <= 0 or step < 0):
        raise ValueError("supply finite observations, positive sigma and scale, nonnegative step")
    missing = np.full(d.shape, np.nan)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        rad = Z95 * np.float64(sigma)
        if method == "delta":
            valid = d > 0
            center = np.divide(scale, d, where=valid, out=missing.copy())
            relative = np.divide(rad, d, where=valid, out=missing.copy())
            return np.maximum(0, center * (1-relative)), center * (1+relative)
        if method not in ("inverse", "expanded"):
            raise ValueError("method must be inverse, expanded, or delta")
        if method == "expanded":
            rad += step / 2
        low_d, high_d = d - rad, d + rad
        lower = np.divide(scale, high_d, where=high_d > 0, out=missing.copy())
        upper = np.where(high_d > 0, np.inf, np.nan)
        np.divide(scale, low_d, where=low_d > 0, out=upper)
        return lower, upper


def rounded(latent, truth, step, phase):
    """Nearest lattice point; phase is the fractional true-disparity cell position."""
    origin = truth - phase * step
    return origin + step * np.floor((latent - origin) / step + .5)
