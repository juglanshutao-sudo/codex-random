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
    missing = np.r_[0, np.cumsum(~good)]
    valid = missing[2*m:] == missing[:-2*m]
    count = int(valid.sum())
    if count == 0:
        return np.nan, 0

    # Difference equal-position gates in the two windows before summing.
    # Each sliding sum uses at most two local chunks. Values outside a pair,
    # including an outlier before a gap, never enter its arithmetic.
    delta = np.subtract(y[m:], y[:-m], where=good[m:] & good[:-m],
                        out=np.zeros(len(y)-m))
    blocks = np.pad(delta, (0, (-len(delta)) % m)).reshape(-1, m)
    suffix = np.cumsum(blocks[:, ::-1], axis=1)[:, ::-1].ravel()
    prefix = np.cumsum(blocks, axis=1).ravel()
    starts = np.flatnonzero(valid)
    sums = suffix[starts].copy()
    across = starts % m != 0
    sums[across] += prefix[starts[across]+m-1]
    means = sums/m
    scale = np.max(np.abs(means))
    if scale == 0:
        return 0., count
    return float(scale*np.sqrt(np.mean((means/scale)**2)/2)), count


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
