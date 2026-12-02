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
    sums: np.ndarray
    squares: np.ndarray
    origin: float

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
        _, index = np.unique(parts, return_inverse=True)
        counts = np.bincount(index)
        if len(counts) < 2:
            raise ValueError("at least two independent parts are required")
        origin = float(delta[0])
        centered = delta - origin
        return cls(counts, np.bincount(index, centered),
                   np.bincount(index, centered**2), origin)


def endpoints(mean, variance, origin):
    spread = Z * np.sqrt(np.maximum(variance, 0))
    return np.stack((origin + mean - spread, origin + mean + spread), axis=-1)


def estimates(parts, picks):
    """Evaluate both point estimators for every chosen cluster sample."""
    g = picks.shape[-1]
    n = parts.counts[picks].sum(axis=-1)
    sums = parts.sums[picks].sum(axis=-1)
    squares = parts.squares[picks].sum(axis=-1)
    pooled_mean = sums / n
    pooled_var = (squares - sums * pooled_mean) / (n - 1)
    row_ends = endpoints(pooled_mean, pooled_var, parts.origin)

    means = (parts.sums / parts.counts)[picks]
    mean = means.mean(axis=-1)
    raw_second = (parts.squares / parts.counts)[picks].mean(axis=-1)
    variance = raw_second - mean**2 + means.var(axis=-1, ddof=1) / g
    part_ends = endpoints(mean, variance, parts.origin)
    return row_ends, part_ends, pooled_var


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
