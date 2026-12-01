"""Split-conformal radii, where the test weight is attached to +infinity."""
import math
import numpy as np


def radii(scores, calibration_weights, target_weights, nominal=0.90):
    scores = np.asarray(scores, dtype=float)
    calibration = np.asarray(calibration_weights, dtype=float)
    target = np.asarray(target_weights, dtype=float)
    if not 0 < nominal < 1:
        raise ValueError("nominal must be between 0 and 1")
    if scores.ndim != 1 or scores.size == 0 or calibration.shape != scores.shape:
        raise ValueError("scores and calibration weights must be matching nonempty vectors")
    if target.ndim != 1 or not target.size:
        raise ValueError("target weights must be a nonempty vector")
    if not np.all(np.isfinite(scores)) or np.any(scores < 0):
        raise ValueError("invalid residual magnitudes")
    if any(np.any(~np.isfinite(w)) or np.any(w <= 0) for w in (calibration, target)):
        raise ValueError("weights must be positive and finite")
    order = np.argsort(scores, kind="stable")
    ordered_scores = np.append(scores[order], np.inf)
    mass = np.cumsum(calibration[order])
    thresholds = nominal * (mass[-1] + target)
    if not np.isfinite(thresholds).all():
        raise ValueError("weight sums overflow; rescale all weights by a common factor")
    return ordered_scores[np.searchsorted(mass, thresholds, side="left")]


def ordinary(scores, nominal=0.90):
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not scores.size or not 0 < nominal < 1:
        raise ValueError("expected a nonempty score vector and a valid nominal coverage")
    if not np.all(np.isfinite(scores)) or np.any(scores < 0):
        raise ValueError("invalid residual magnitudes")
    rank = math.ceil(nominal * (len(scores) + 1))
    if rank > len(scores):
        return np.inf
    return np.partition(scores, rank - 1)[rank - 1]
