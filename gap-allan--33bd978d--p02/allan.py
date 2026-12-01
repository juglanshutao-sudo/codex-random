"""Overlapping Allan deviation of fractional-frequency gate averages."""
import numpy as np


def oadev(readings, m):
    """Return (deviation, pair count), requiring 2m consecutive finite gates."""
    y = np.asarray(readings, dtype=float)
    if y.ndim != 1 or not isinstance(m, (int, np.integer)) or m < 1:
        raise ValueError("expected a 1-D series and a positive integer averaging factor")
    good = np.isfinite(y)
    if len(y) < 2*m or not good.any():
        return np.nan, 0
    # Center the prefix sums to reduce cancellation for offset frequency records.
    values = np.where(good, y - y[good][0], 0.0)
    prefix = np.r_[0., np.cumsum(values)]
    missing = np.r_[0, np.cumsum(~good)]
    valid = missing[2*m:] == missing[:-2*m]
    count = int(valid.sum())
    if count == 0:
        return np.nan, 0
    differences = (prefix[2*m:] - 2*prefix[m:-m] + prefix[:-2*m])[valid]/m
    return float(np.sqrt(np.mean(differences**2)/2)), count


def estimates(y, m):
    """Compare complete contiguous pairs, last-observation hold and compressed time."""
    y = np.asarray(y, dtype=float)
    good = np.isfinite(y)
    indices = np.maximum.accumulate(np.where(good, np.arange(len(y)), -1))
    held = y[indices[indices >= 0]]
    return {
        "contiguous": oadev(y, m),
        "hold": oadev(held, m),
        "compress": oadev(y[good], m),
    }
