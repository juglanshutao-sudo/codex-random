"""Single-pair limits of agreement for clustered paired observations."""
from dataclasses import dataclass
from functools import lru_cache
from statistics import NormalDist

import numpy as np
from scipy.stats import t

Z = NormalDist().inv_cdf(0.975)
METHODS = ("iid_rows", "cluster_rows", "cluster_parts")
ENDPOINTS = ("lower", "upper")


@dataclass(frozen=True)
class PartMoments:
    counts: np.ndarray
    means: np.ndarray
    within_ss: np.ndarray

    @classmethod
    def from_pairs(cls, parts, a, b):
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        parts = np.asarray(parts)
        if a.ndim != 1 or a.shape != b.shape or parts.shape != a.shape or not len(a):
            raise ValueError("part, A and B must be matched, nonempty vectors")
        delta = a - b
        if not np.isfinite(delta).all():
            raise ValueError("paired differences must be finite")
        if any(not str(part).strip() for part in parts):
            raise ValueError("part IDs must be nonempty")
        _, first, index = np.unique(parts, return_index=True, return_inverse=True)
        counts = np.bincount(index)
        if len(counts) < 2:
            raise ValueError("at least two independent parts are required")
        anchors = delta[first]
        local = delta - anchors[index]
        shifts = np.bincount(index, weights=local) / counts
        residual = local - shifts[index]
        within_ss = np.bincount(index, weights=residual**2)
        return cls(counts, anchors + shifts, within_ss)


def endpoints(mean, variance):
    spread = Z * np.sqrt(variance)
    return np.stack((mean - spread, mean + spread), axis=-1)


def estimates(parts, picks):
    """Merge within-part and between-part sums of squares in each resample."""
    counts = parts.counts[picks]
    means = parts.means[picks]
    within_ss = parts.within_ss[picks]
    n = counts.sum(axis=-1)
    g = picks.shape[-1]
    # Every resample gets its own origin, including draws that omit an outlier.
    origin = means[..., :1]
    shifted = means - origin
    row_shift = (shifted * counts).sum(axis=-1, keepdims=True) / n[..., None]
    between_ss = (counts * (shifted - row_shift)**2).sum(axis=-1)
    row_variance = (within_ss.sum(axis=-1) + between_ss) / (n - 1)
    row_ends = endpoints((origin + row_shift)[..., 0], row_variance)

    part_shift = shifted.mean(axis=-1, keepdims=True)
    between_var = ((shifted - part_shift)**2).sum(axis=-1) / (g - 1)
    part_variance = (within_ss / counts).mean(axis=-1) + between_var
    part_ends = endpoints((origin + part_shift)[..., 0], part_variance)
    if not np.isfinite(row_ends).all() or not np.isfinite(part_ends).all():
        raise ValueError("numeric range exceeded; rescale both instruments to a larger unit")
    return row_ends, part_ends, row_variance


@lru_cache(maxsize=2048)
def critical(n):
    return float(t.ppf(0.975, n - 1))


def intervals(parts, rng, draws):
    """Return method -> (point, CI-low, CI-high), each indexed by endpoint."""
    if draws < 2:
        raise ValueError("at least two bootstrap replicates required")
    g = len(parts.counts)
    n = int(parts.counts.sum())
    row, part, variance = estimates(parts, np.arange(g))
    half_width = critical(n) * np.sqrt(variance * (1/n + Z**2/(2*(n-1))))
    result = {"iid_rows": (row, row - half_width, row + half_width)}
    boot_rows = np.empty((draws, 2))
    boot_parts = np.empty((draws, 2))
    # Cap the resampling matrix even when the caller requests many draws.
    block = max(1, min(draws, 262_144 // g))
    for start in range(0, draws, block):
        stop = min(start + block, draws)
        picks = rng.integers(g, size=(stop - start, g))
        boot_rows[start:stop], boot_parts[start:stop], _ = estimates(parts, picks)
    for key, point, boot in (("cluster_rows", row, boot_rows),
                             ("cluster_parts", part, boot_parts)):
        lo, hi = np.quantile(boot, [0.025, 0.975], axis=0, method="linear")
        result[key] = (point, lo, hi)
    return result
