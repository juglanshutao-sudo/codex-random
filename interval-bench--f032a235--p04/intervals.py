"""Stratum-specific, independent-binomial risk difference intervals."""
from dataclasses import dataclass

import numpy as np
from scipy.fft import irfft, rfft
from scipy.special import betainc, ndtri

GRID = 512
Z = ndtri(.975)


def wilson(x, n):
    p = x / n
    scale = 1 + Z**2 / n
    mid = (p + Z**2 / (2 * n)) / scale
    radius = Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2)) / scale
    return mid - radius, mid + radius


def newcombe(x0, n0, x1, n1):
    p0, p1 = x0 / n0, x1 / n1
    lo0, hi0 = wilson(x0, n0)
    lo1, hi1 = wilson(x1, n1)
    return (p1 - p0 - np.hypot(p1 - lo1, hi0 - p0),
            p1 - p0 + np.hypot(hi1 - p1, p0 - lo0))


def agresti_caffo(x0, n0, x1, n1):
    p0, p1 = (1 + x0) / (2 + n0), (1 + x1) / (2 + n1)
    radius = Z * np.sqrt(p0 * (1 - p0) / (n0 + 2) + p1 * (1 - p1) / (n1 + 2))
    return np.maximum(-1, p1 - p0 - radius), np.minimum(1, p1 - p0 + radius)


def prior(x, n, cap):
    """Beta parameters as integer hundredths. Leave out the last-axis target."""
    peers = x.shape[-1] - 1
    weak = np.full_like(x, 50, dtype=np.int64)
    if peers < 2:
        return weak, weak
    rate = x / n
    excluded_sum = lambda a: a.sum(axis=-1, keepdims=True) - a
    avg = excluded_sum(rate) / peers
    var = (excluded_sum(rate**2) - peers * avg**2) / (peers - 1)
    noise = excluded_sum(rate * (1 - rate) / np.maximum(1, n - 1)) / peers
    concentration = np.clip(avg * (1 - avg) / np.maximum(1e-6, var - noise) - 1, 2, cap)
    strength = np.exp2(np.floor(np.log2(concentration))).astype(np.int64)
    # A small tolerance makes rational halfway cases insensitive to summation order.
    center = np.clip(5 * np.floor(avg * 20 + .5 + 1e-12).astype(np.int64), 1, 99)
    fallback = ((excluded_sum(x) == 0) | (excluded_sum(n - x) == 0)
                | (excluded_sum((n == 1).astype(int)) > 0))
    return np.where(fallback, 50, strength * center), np.where(fallback, 50, strength * (100-center))


@dataclass
class Posterior:
    a: np.ndarray
    b: np.ndarray
    mean: np.ndarray
    strength: np.ndarray


def posterior(x, n, cap):
    if cap is None:
        a = b = np.full_like(x, 50, dtype=np.int64)
    else:
        a, b = prior(x, n, cap)
    a_post = a + 100 * x
    b_post = b + 100 * (n - x)
    return Posterior(a_post, b_post, a_post / (a_post + b_post), (a + b) / 100)


def spectra(a, b, grid):
    """Index the distinct Beta marginals before computing their Fourier transforms."""
    shape, inverse = np.unique(np.stack((a.ravel(), b.ravel()), axis=1),
                               axis=0, return_inverse=True)
    edges = np.arange(grid + 1) / grid
    transforms = np.empty((len(shape), grid + 1), dtype=np.complex128)
    for start in range(0, len(shape), 256):
        group = shape[start:start+256] / 100
        cdf = betainc(group[:, 0, None], group[:, 1, None], edges)
        transforms[start:start+len(group)] = rfft(np.diff(cdf, axis=1), n=2*grid)
    return transforms, inverse.ravel()


def beta_difference(old, new, alpha=.05, grid=GRID):
    """Outward-rounded equal-tailed difference interval for discrete Beta marginals."""
    old_fft, old_index = spectra(old.a, old.b, grid)
    new_fft, new_index = spectra(new.a, new.b, grid)
    ids, inverse = np.unique(new_index * len(old_fft) + old_index, return_inverse=True)
    endpoints = np.empty((2, len(ids)))
    for start in range(0, len(ids), 200):
        keys = ids[start:start+200]
        cross = new_fft[keys // len(old_fft)] * np.conj(old_fft[keys % len(old_fft)])
        mass = irfft(cross, n=2*grid)
        # Signed lattice differences -(H-1), ..., 0, ..., H-1.
        cdf = np.cumsum(np.concatenate((mass[:, grid+1:], mass[:, :grid]), axis=1), axis=1)
        for i, (q, pad) in enumerate(((alpha/2 - 1e-12, -1), (1-alpha/2 + 1e-12, 1))):
            index = np.sum(cdf < q, axis=1)
            endpoints[i, start:start+len(keys)] = np.clip((index-grid+1+pad)/grid, -1, 1)
    return tuple(row[inverse].reshape(old.a.shape) for row in endpoints)


def evaluate(x0, n0, x1, n1, cap, alpha):
    old, new = posterior(x0, n0, cap), posterior(x1, n1, cap)
    jeff0, jeff1 = posterior(x0, n0, None), posterior(x1, n1, None)
    axes = dict(axis=-1, keepdims=True)
    pooled = newcombe(x0.sum(**axes), np.broadcast_to(n0, x0.shape).sum(**axes),
                      x1.sum(**axes), np.broadcast_to(n1, x1.shape).sum(**axes))
    return {
        "borrow": beta_difference(old, new, alpha),
        "newcombe": newcombe(x0, n0, x1, n1),
        "jeffreys": beta_difference(jeff0, jeff1),
        "agresti_caffo": agresti_caffo(x0, n0, x1, n1),
        "pooled": tuple(np.broadcast_to(end, x0.shape) for end in pooled),
    }, (old, new)
