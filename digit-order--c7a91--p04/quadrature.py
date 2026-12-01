"""Paired scrambled Sobol coordinate assignment experiment."""
import math

import numpy as np
from scipy.stats import qmc

SCHEMES = ("early", "reverse", "iid")
D = 32
WEIGHTS = 0.9 * 0.8 ** np.arange(D)
EQUAL = np.full(D, np.sqrt(np.mean(WEIGHTS**2)))


def evaluate(points, weights, *, additive=False):
    terms = (2 * points - 1) * weights
    if additive:
        return 1 + terms.sum(axis=1)
    return np.prod(1 + terms, axis=1)


def designs(seed, replicate, power):
    # Named stream keys make a replicate independent of execution order.
    sobol_rng = np.random.default_rng(np.random.SeedSequence([seed, replicate, 1]))
    iid_rng = np.random.default_rng(np.random.SeedSequence([seed, replicate, 2]))
    net = qmc.Sobol(d=D, bits=30, scramble=True, rng=sobol_rng)
    return net.random_base2(power), iid_rng.random((2**power, D))


def sample_rows(seed, replicate, powers, primary_power):
    net, iid = designs(seed, replicate, max(powers))
    for case, weights in (("product", WEIGHTS), ("equal", EQUAL), ("additive", WEIGHTS)):
        additive = case == "additive"
        case_powers = powers if case == "product" else [primary_power]
        limit = 2**max(case_powers)
        arrays = [evaluate(points[:limit], coef, additive=additive)
                  for points, coef in ((net, weights), (net, weights[::-1]), (iid, weights))]
        if case == "equal" and not np.array_equal(arrays[0], arrays[1]):
            raise ArithmeticError("Equal-weight permutation changed function values")
        for m in case_powers:
            n = 2**m
            yield {"replicate":replicate, "case":case, "m":m, "n":n,
                   **{k: float(arr[:n].mean() - 1) for k, arr in zip(SCHEMES, arrays)}}


def rmse(errors, axis=0):
    return np.sqrt(np.mean(np.square(errors), axis=axis))


def paired_intervals(errors, draws, seed, alpha):
    rng = np.random.default_rng(seed)
    ratios = np.empty((draws, 2))
    for start in range(0, draws, 128):
        stop = min(start + 128, draws)
        indices = rng.integers(0, len(errors), size=(stop - start, len(errors)))
        values = rmse(errors[indices], axis=1)
        if np.any(values[:, 1:] == 0):
            raise ValueError("Undefined RMSE ratio with zero baseline error")
        ratios[start:stop] = values[:, :1] / values[:, 1:]
    return np.quantile(ratios, [alpha/2, 1-alpha/2], axis=0).T


def exact_iid_rmse(weights, n, *, additive=False):
    variance = np.sum(weights**2 / 3) if additive else np.expm1(np.log1p(weights**2 / 3).sum())
    return math.sqrt(variance / n)
