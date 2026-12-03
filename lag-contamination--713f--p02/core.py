"""One-dimensional empirical semivariograms. Each pair is counted once."""
from math import fsum, sqrt
from random import Random
from statistics import fmean


def profile(n, rho, seed):
    rng = Random(seed)
    values = [rng.gauss(0, 1)]
    innovation_sd = sqrt(1 - rho * rho)
    for _ in range(n - 1):
        values.append(rho * values[-1] + innovation_sd * rng.gauss(0, 1))
    return values


def shifted(values, start, width, amplitude):
    return [v + (amplitude if start <= i < start + width else 0)
            for i, v in enumerate(values)]


def boundary_pairs(n, lag, start, width):
    """Endpoint pairs with exactly one point in the shifted interval."""
    stop = start + width
    return [(i, i + lag) for i in range(n - lag)
            if (start <= i < stop) != (start <= i + lag < stop)]


def estimate(values, lag):
    if not 1 <= lag < len(values):
        raise ValueError("滞后须介于 1 与测点数减一之间")
    diffs = [abs(values[i + lag] - values[i]) for i in range(len(values) - lag)]
    pairs = len(diffs)
    matheron = fsum(x * x for x in diffs) / (2 * pairs)
    correction = 0.457 + 0.494 / pairs + 0.045 / pairs**2
    cressie = fmean(map(sqrt, diffs))**4 / (2 * correction)
    return matheron, cressie
