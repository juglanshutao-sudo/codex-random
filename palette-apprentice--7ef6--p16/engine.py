"""Deterministic constrained sRGB quantization and image distortion metrics."""

from hashlib import sha256
from math import ceil, sqrt
import struct

import numpy as np


ALGORITHM = "weighted-rgb8-lloyd-v1"
SCHEMA = 1
RESTARTS = 4
MAX_ITERATIONS = 64
MAX_PIXELS = 4_000_000


def packed(rgb):
    flat = rgb.reshape(-1, 3).astype(np.int32, copy=False)
    return (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]


def unpacked(colors):
    return np.column_stack((colors >> 16, (colors >> 8) & 255, colors & 255))


def image_digest(rgb):
    height, width = rgb.shape[:2]
    return sha256(struct.pack(">II", width, height) + rgb.tobytes()).hexdigest()


def nearest(colors, centers):
    """Return row indices and squared distances, resolving ties in palette order."""
    centers = np.asarray(centers, dtype=np.int32)
    center_norms = (centers * centers).sum(axis=1, dtype=np.int32)
    indices = np.empty(len(colors), dtype=np.uint8)
    errors = np.empty(len(colors), dtype=np.int32)
    block = max(1, 524_288 // len(centers))
    for start in range(0, len(colors), block):
        stop = min(start + block, len(colors))
        subset = colors[start:stop].astype(np.int32, copy=False)
        scores = subset @ centers.T
        scores *= -2
        scores += center_norms
        scores += (subset * subset).sum(axis=1, dtype=np.int32)[:, None]
        winners = scores.argmin(axis=1)
        indices[start:stop] = winners
        errors[start:stop] = scores[np.arange(len(winners)), winners]
    return indices, errors


def initialize(colors, counts, locked, target_size, rng):
    centers = [tuple(color) for color in locked]
    if centers:
        _, gaps = nearest(colors, centers)
    else:
        gaps = np.ones(len(colors), dtype=np.int32)
    while len(centers) < target_size:
        weights = counts * gaps
        total = weights.sum()
        if total == 0:
            break
        if rng is None:
            choice = weights.argmax()
        else:
            ticket = rng.integers(total)
            choice = np.searchsorted(weights.cumsum(), ticket, side="right")
        color = colors[choice]
        if centers:
            new_gaps = ((colors - color) ** 2).sum(axis=1, dtype=np.int32)
            gaps = np.minimum(gaps, new_gaps)
        else:
            gaps = ((colors - color) ** 2).sum(axis=1, dtype=np.int32)
        centers.append(tuple(color))
    return np.array(centers, dtype=np.int32)


def lloyd(colors, counts, centers, fixed):
    for iteration in range(1, MAX_ITERATIONS + 1):
        labels, residuals = nearest(colors, centers)
        size = len(centers)
        mass = np.bincount(labels, weights=counts, minlength=size).astype(np.int64)
        active = np.flatnonzero(mass[fixed:]) + fixed
        next_centers = centers.copy()
        for channel in range(3):
            value = np.bincount(
                labels, weights=counts * colors[:, channel], minlength=size
            ).astype(np.int64)
            next_centers[active, channel] = (2 * value[active] + mass[active]) // (2 * mass[active])

        vacant = np.flatnonzero(mass[fixed:] == 0) + fixed
        if len(vacant):
            occupied = set(map(tuple, next_centers[np.r_[0:fixed, active]]))
            ranked = np.argsort(-(counts * residuals), kind="stable")
            possible = (color for color in colors[ranked] if tuple(color) not in occupied)
            for index in vacant:
                color = next(possible, None)
                if color is None:
                    break
                next_centers[index] = color

        if np.array_equal(centers, next_centers):
            return centers, iteration, True
        centers = next_centers
    return centers, MAX_ITERATIONS, False


def fit(rgb, budget, locked, seed):
    """Fit on all pixel counts and keep the smallest training SSE across restarts."""
    if type(budget) is not int or not 1 <= budget <= 256:
        raise ValueError("budget must be an integer from 1 to 256")
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("seed must be an unsigned 64-bit integer")
    locked = [tuple(color) for color in locked]
    if any(len(color) != 3 or any(type(x) is not int or not 0 <= x <= 255 for x in color)
           for color in locked):
        raise ValueError("each locked color must have three 8-bit integer channels")
    if len(locked) > budget or len(set(locked)) != len(locked):
        raise ValueError("locks must be distinct and fit within the budget")

    values, counts = np.unique(packed(rgb), return_counts=True)
    colors = unpacked(values)
    rng = np.random.default_rng(seed)
    best = None
    attempts = []
    for attempt in range(RESTARTS):
        centers = initialize(colors, counts, locked, budget, None if attempt == 0 else rng)
        centers, iterations, converged = lloyd(colors, counts, centers, len(locked))
        _, errors = nearest(colors, centers)
        sse = int(counts @ errors.astype(np.int64))
        deduplicated = list(dict.fromkeys(map(tuple, centers.tolist())))
        attempts.append({
            "sse": sse,
            "iterations": iterations,
            "converged": converged,
            "codebook_size": len(deduplicated),
        })
        score = (sse, -len(deduplicated), attempt)
        if best is None or score < best[0]:
            best = (score, deduplicated)
        if sse == 0 or len(locked) == budget:
            break

    (_, _, winner), palette = best
    return {
        "schema_version": SCHEMA,
        "space": "sRGB8",
        "budget": budget,
        "seed": seed,
        "swatches": [
            {"rgb": list(color), "locked": index < len(locked)}
            for index, color in enumerate(palette)
        ],
        "training": {
            "algorithm": ALGORITHM,
            "image_sha256": image_digest(rgb),
            "size": [rgb.shape[1], rgb.shape[0]],
            "source_colors": len(values),
            "sse": attempts[winner]["sse"],
            "winning_attempt": winner + 1,
            "attempts": attempts,
        },
    }


def map_rgb(rgb, centers):
    values, inverse = np.unique(packed(rgb), return_inverse=True)
    lookup, _ = nearest(unpacked(values), centers)
    indices = lookup[inverse].reshape(rgb.shape[:2])
    return np.asarray(centers, dtype=np.uint8)[indices], indices


def uniform_grid(budget):
    """Farthest subset of a regularly spaced, fixed cube with exactly K points."""
    if budget == 1:
        return [(128, 128, 128)]
    side = 2
    while side**3 < budget:
        side += 1
    axis = [(255 * i + (side - 1) // 2) // (side - 1) for i in range(side)]
    cube = np.array([(r, g, b) for r in axis for g in axis for b in axis], dtype=np.int32)
    palette = [tuple(cube[0].tolist())]
    gaps = (cube**2).sum(axis=1)
    while len(palette) < budget:
        winner = cube[gaps.argmax()]
        palette.append(tuple(winner.tolist()))
        gaps = np.minimum(gaps, ((cube - winner) ** 2).sum(axis=1))
    return palette


def rgb_to_lab(rgb):
    """CIELAB, sRGB transfer function, D65 reference white and two-degree observer."""
    rgb = np.asarray(rgb, dtype=np.float64) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    matrix = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ])
    xyz = (linear @ matrix.T) / np.array([0.95047, 1.0, 1.08883])
    delta = 6 / 29
    f = np.where(xyz > delta**3, np.cbrt(xyz), xyz / (3 * delta**2) + 4 / 29)
    return np.stack(
        (116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])),
        axis=-1,
    )


def metrics(source, mapped):
    source = source.reshape(-1, 3)
    mapped = mapped.reshape(-1, 3)
    distances = np.empty(len(source), dtype=np.float64)
    sse = 0
    for start in range(0, len(source), 32_768):
        stop = min(start + 32_768, len(source))
        original, result = source[start:stop], mapped[start:stop]
        diff = original.astype(np.int32) - result
        sse += int((diff**2).sum(dtype=np.int64))
        distances[start:stop] = np.linalg.norm(rgb_to_lab(original) - rgb_to_lab(result), axis=1)
    rank = ceil(0.95 * len(distances)) - 1
    return {
        "rgb_sse": sse,
        "rgb_rmse": round(sqrt(sse / source.size), 6),
        "delta_e76_mean": round(float(distances.mean()), 6),
        "delta_e76_p95": round(float(np.partition(distances, rank)[rank]), 6),
    }
