"""Shared data contract, representation, model and review routing."""
import hashlib
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

ROOT = Path(__file__).resolve().parent
DATA_SHA = "cc0d7607f0f0eca4777e628e47e2b7e0284d4683345733ac57776538af86f4d5"
SEEDS = (101, 211, 307)
CONDITIONS = ("complete", "single", "double")


def load_data():
    path = ROOT / "data" / "pendigits.npz"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DATA_SHA:
        raise ValueError("packaged dataset SHA-256 mismatch")
    with np.load(path, allow_pickle=False) as archive:
        return archive["tra"], archive["tes"]


def parse_trace(trace):
    if not isinstance(trace, list) or len(trace) != 8:
        raise ValueError("trace requires eight points, each [x,y] or null")
    points = np.full((8, 2), np.nan)
    for i, point in enumerate(trace):
        if point is None:
            continue
        if (not isinstance(point, list) or len(point) != 2
                or any(type(v) not in (float, int) or not (0 <= v <= 100) for v in point)):
            raise ValueError(f"point {i} requires two finite coordinates from 0 to 100, or null")
        points[i] = point
    gap = np.flatnonzero(np.isnan(points[:, 0]))
    if len(gap) and (0 in gap or 7 in gap or len(gap) > 2 or gap[-1] - gap[0] + 1 != len(gap)):
        raise ValueError("supported gaps are one or two contiguous internal points")
    return points


def mask_points(points, size, rng):
    visible = points.astype(float, copy=True)
    if size:
        starts = rng.integers(1, 8 - size, size=len(points))
        for offset in range(size):
            visible[np.arange(len(points)), starts + offset] = np.nan
    return visible


def encode(points):
    """Interpolate entire internal gaps from the surrounding observed anchors."""
    missing = np.isnan(points[:, :, 0])
    filled = points.copy()
    for i in np.flatnonzero(missing.any(axis=1)):
        gaps = np.flatnonzero(missing[i])
        left, right = gaps[0] - 1, gaps[-1] + 1
        weights = (gaps - left)[:, None] / (right - left)
        filled[i, gaps] = (1 - weights) * filled[i, left] + weights * filled[i, right]
    return np.column_stack([filled.reshape(len(points), 16), missing])


def train(table, seed, augmented):
    points = table[:, :16].reshape(-1, 8, 2)
    labels = table[:, 16]
    clean = encode(points.astype(float))
    train_rng = np.random.default_rng(np.random.SeedSequence([seed, 0]))
    second = encode(mask_points(points, 1, train_rng)) if augmented else clean
    classifier = ExtraTreesClassifier(n_estimators=48, max_leaf_nodes=600, max_features="sqrt",
                                      random_state=seed, n_jobs=1)
    classifier.fit(np.vstack([clean, second]), np.tile(labels, 2))
    return classifier


def top_two(classifier, features):
    scores = classifier.predict_proba(features)
    order = np.argsort(-scores, axis=1, kind="stable")[:, :2]
    best = np.take_along_axis(scores, order, axis=1)
    return classifier.classes_[order], best, np.round(best[:, 0] - best[:, 1], 12)


def review_ranks(margins):
    # Stable sort implements original input order as the tie breaker.
    order = np.argsort(margins, kind="stable")
    ranks = np.empty(len(order), dtype=int)
    ranks[order] = np.arange(1, len(order) + 1)
    return ranks
