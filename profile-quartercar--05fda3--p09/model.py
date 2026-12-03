"""Golden Car slope-state recurrence on a single, regularly sampled wheel path."""
from functools import lru_cache

import numpy as np
from scipy.linalg import expm

SPEED = 80 / 3.6
K_TIRE, K_SUSP, DAMPING, MASS_RATIO = 653.0, 63.3, 6.0, 0.15
INIT_STANDARD_M = 11.0


@lru_cache(maxsize=16)
def transfer(dx):
    """Exponentiate the augmented ODE so a held road slope is integrated exactly."""
    k, s, c, u = K_TIRE, K_SUSP, DAMPING, MASS_RATIO
    system = np.array([
        [0, 1, 0, 0, 0],
        [-s, -c, s, c, 0],
        [0, 0, 0, 1, 0],
        [s/u, c/u, -(k+s)/u, -c/u, k/u],
        [0, 0, 0, 0, 0],
    ])
    step = expm(system * (dx / SPEED))
    return step[:4, :4], step[:4, 4]


def base_samples(dx):
    return max(1, int(np.floor(0.25 / dx + 0.5)))


def has_initial_lead(interval_count, dx, init_m):
    return dx * (interval_count + 1e-8) >= init_m


def interval_travel(z, dx, init_m=INIT_STANDARD_M):
    """Suspension travel in metres for each raw interval; NA has no coverage.

    The forward difference over k steps averages k consecutive raw slopes.
    For k>1 the last k-1 raw intervals lack this forward support.
    """
    z = np.asarray(z, dtype=float)
    result = np.full(len(z) - 1, np.nan)
    if not has_initial_lead(len(result), dx, init_m):
        return result
    initial_slope = (np.interp(init_m, np.arange(len(z)) * dx, z) - z[0]) / init_m
    state = np.array([initial_slope, 0.0, initial_slope, 0.0])
    count = base_samples(dx)
    slopes = (z[count:] - z[:-count]) / (count * dx)
    advance, force = transfer(dx)
    for i, slope in enumerate(slopes):
        state = advance @ state + force * slope
        result[i] = abs(state[0] - state[2]) * dx
    return result
