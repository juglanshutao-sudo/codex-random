"""Split-conformal radii, where the test weight is attached to +infinity."""
from bisect import bisect_left
from fractions import Fraction
from itertools import accumulate
from math import ceil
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
    if (calibration == calibration[0]).all() and (target == calibration[0]).all():
        return np.full(target.size, ordinary(scores, nominal))

    # Binary floating weights are dyadic rationals. Put them on one integer
    # scale so an exact boundary and its adjacent float remain distinguishable.
    level = Fraction(str(nominal))
    order = np.argsort(scores, kind="stable")
    ordered_scores = np.append(scores[order], np.inf)
    ratios = [float(w).as_integer_ratio() for w in np.concatenate((calibration[order], target))]
    denominator = max(d for _, d in ratios)
    masses = [n * (denominator // d) for n, d in ratios]
    cumulative = list(accumulate(masses[:scores.size]))
    total = cumulative[-1]
    left = [mass * level.denominator for mass in cumulative]
    indices = [bisect_left(left, (total + test_mass) * level.numerator)
               for test_mass in masses[scores.size:]]
    return ordered_scores[indices]


def split_rank(n, nominal):
    return ceil(Fraction(str(nominal)) * (n + 1))


def ordinary(scores, nominal=0.90):
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not scores.size or not 0 < nominal < 1:
        raise ValueError("expected a nonempty score vector and a valid nominal coverage")
    if not np.all(np.isfinite(scores)) or np.any(scores < 0):
        raise ValueError("invalid residual magnitudes")
    rank = split_rank(len(scores), nominal)
    if rank > len(scores):
        return np.inf
    return np.partition(scores, rank - 1)[rank - 1]
