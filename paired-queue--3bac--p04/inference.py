"""Inference on independent replication-level queue differences."""
import math
import numpy as np
from scipy.stats import t
from model import generator


def arm_stats(a, b):
    d = a - b
    variance = float(d.var(ddof=1))
    mean = float(d.mean())
    se = math.sqrt(variance / len(d))
    half = float(t.ppf(.975, len(d) - 1)) * se
    return {"mean": mean, "variance": variance, "mcse": se,
            "mean_ci95": [mean - half, mean + half] if se else None,
            "covariance_ab": float(np.cov(a, b, ddof=1)[0, 1]),
            "mean_a": float(a.mean()), "mean_b": float(b.mean())}


def variance_ratio_ci(common, independent, draws, rng):
    """Independent arm resampling. Every element is already a whole paired difference."""
    if draws < 199 or min(common.var(), independent.var()) == 0:
        return None
    ratios = []
    n = len(common)
    batch = max(1, min(64, 262144 // n))
    for offset in range(0, draws, batch):
        shape = (min(batch, draws - offset), n)
        denominator = common[rng.integers(n, size=shape)].var(axis=1, ddof=1)
        numerator = independent[rng.integers(n, size=shape)].var(axis=1, ddof=1)
        if (denominator == 0).any():
            return None
        ratios.extend(numerator / denominator)
    return np.quantile(ratios, [.025, .975]).tolist()


def summarize(records, case_id, draws):
    a, b, x, y = np.array(records, dtype=float).T
    common, independent = arm_stats(a, b), arm_stats(x, y)
    denominator = common["variance"]
    return {"replications": len(a), "common": common, "independent": independent,
            "variance_ratio": independent["variance"] / denominator if denominator else None,
            "ratio_ci95": variance_ratio_ci(a-b, x-y, draws, generator(17321, 2, case_id))}
