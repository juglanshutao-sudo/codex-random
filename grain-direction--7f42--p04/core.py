"""Analytic box-filtered periodic textures and randomized pixel samplers."""
import math

import numpy as np
from scipy.stats import qmc

METHODS = ("uniform", "square", "rectangle", "sobol")


def square_side(budget):
    side = math.isqrt(budget)
    if side < 2 or side * side != budget or side % 2 or budget & (budget - 1):
        raise ValueError("budget must be 4, 16, 64, 256, ...")
    return side


def strata(rng, trials, nx, ny):
    """One independently jittered point per cell of the unit square."""
    y, x = np.indices((ny, nx))
    indices = np.stack([x.ravel(), y.ravel()], axis=1)
    return (indices + rng.random((trials, nx * ny, 2))) / [nx, ny] - 0.5


def samplers(seed, trials, budget):
    side = square_side(budget)
    streams = seed.spawn(len(METHODS))
    return {
        "uniform": np.random.default_rng(streams[0]).random((trials, budget, 2)) - 0.5,
        "square": strata(np.random.default_rng(streams[1]), trials, side, side),
        "rectangle": strata(np.random.default_rng(streams[2]), trials, 2 * side, side // 2),
        "sobol": np.stack([
            qmc.Sobol(2, scramble=True, rng=np.random.default_rng(child))
            .random_base2(budget.bit_length() - 1) - 0.5
            for child in streams[3].spawn(trials)
        ]),
    }


def integral(frequency, angle, phases, harmonics):
    """Mean texture over the centered unit box. Angles and phases are radians."""
    value = np.full(len(angle), 0.5)
    for i, (order, amplitude) in enumerate(harmonics):
        f = frequency * order
        transfer = np.sinc(f * np.cos(angle)) * np.sinc(f * np.sin(angle))
        value += amplitude * np.sin(phases[:, i]) * transfer
    return value


def estimate(points, frequency, angle, phases, harmonics):
    projected = points[:, :, 0] * np.cos(angle)[:, None] + points[:, :, 1] * np.sin(angle)[:, None]
    value = np.full(len(angle), 0.5)
    for i, (order, amplitude) in enumerate(harmonics):
        samples = np.sin(2 * np.pi * frequency * order * projected + phases[:, i, None])
        value += amplitude * samples.mean(axis=1)
    return value


def validate(config):
    for key in ("design_frequencies", "holdout_frequencies", "widths_deg", "budgets"):
        values = config[key]
        if not values or len(values) != len(set(values)) or not all(math.isfinite(v) for v in values):
            raise ValueError(f"{key} must have distinct finite values")
    for n in config["budgets"]:
        square_side(n)
    if config["trials"] < 2 or config["bootstrap"] < 199:
        raise ValueError("need at least 2 trials and 199 bootstrap resamples")
    widths = config["widths_deg"]
    if widths != sorted(widths) or min(widths) < 0 or max(widths) > 90:
        raise ValueError("widths must increase within [0,90]")
    for split in ("design", "holdout"):
        if min(config[f"{split}_frequencies"]) < 0:
            raise ValueError("frequency in cycles per pixel must be nonnegative")
        h = config[f"{split}_harmonics"]
        if [order for order, _ in h] not in ([1], [1, 3]):
            raise ValueError("supported harmonic orders are [1] or [1,3]")
        if not all(math.isfinite(a) for _, a in h) or sum(abs(a) for _, a in h) > 0.5:
            raise ValueError("total absolute amplitude must be finite and at most 0.5")
