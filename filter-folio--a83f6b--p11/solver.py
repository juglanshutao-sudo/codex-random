"""Bounded two-view inverse in linear light. Inputs are N×2 targets."""
from itertools import product
import numpy as np


def decode(byte):
    s = np.asarray(byte, dtype=float) / 255
    return np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)


def encode(linear):
    v = np.clip(linear, 0, 1)
    s = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
    return np.floor(s * 255 + .5).astype('uint8')


def solve(target, matrix, low, high):
    """Search the box interior, faces, edges and corners. Ties prefer neutral."""
    target = np.asarray(target, dtype=float)
    neutral = np.broadcast_to(target.mean(axis=1, keepdims=True), (len(target), 3))
    best = np.zeros_like(neutral)
    best_loss = np.full(len(target), np.inf)
    best_tint = np.full(len(target), np.inf)
    for state in product((-1, 0, 1), repeat=3):
        state = np.asarray(state)
        free = state == 0
        rgb = np.where(state == 1, high, low) + np.zeros_like(best)
        if np.any(free):
            rgb[:, free] = neutral[:, free]
            residual = target - rgb @ matrix.T
            # Among the least-squares solutions on this face, this is
            # the shortest displacement from its neutral reference.
            rgb[:, free] += residual @ np.linalg.pinv(matrix[:, free]).T
        allowed = np.all((rgb >= low - 1e-12) & (rgb <= high + 1e-12), axis=1)
        rgb = np.clip(rgb, low, high)
        loss = np.sum((rgb @ matrix.T - target) ** 2, axis=1)
        tint = np.sum((rgb - neutral) ** 2, axis=1)
        tol = 1e-24 + 1e-13 * loss
        update = allowed & ((loss < best_loss - tol) |
                            ((np.abs(loss - best_loss) <= tol) & (tint < best_tint)))
        best[update] = rgb[update]
        best_loss[update] = loss[update]
        best_tint[update] = tint[update]
    return best
