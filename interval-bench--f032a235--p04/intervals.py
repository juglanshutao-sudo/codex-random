"""Stratum-specific, independent-binomial risk difference intervals."""
from dataclasses import dataclass
from fractions import Fraction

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


def equal_n_prior(x, n, cap):
    """Use integer moments and cross-products for equal denominators."""
    m = x.shape[-1] - 1
    mn = m * n
    # This overbounds intermediate products; CLI-scale counts can exceed int64.
    bound = 2 * mn**2 * max(1_000_000, (cap+1) * m*m*n, 40)
    if bound > np.iinfo(np.int64).max:
        x = x.astype(object)
    total = x.sum(axis=-1, keepdims=True) - x
    squares = x*x
    total_sq = squares.sum(axis=-1, keepdims=True) - squares
    variance_num = (m*total_sq-total**2)*(n-1) - (n*total-total_sq)*(m-1)
    mean_product = total*(mn-total)
    strength = np.full(x.shape, 2, dtype=np.int64)
    for candidate in (4, 8, 16):
        if candidate <= cap:
            # mu(1-mu) >= (candidate+1) * max(corrected variance, 1e-6).
            pass_variance = mean_product*(m-1)*(n-1) >= (candidate+1)*m*variance_num
            pass_floor = mean_product*1_000_000 >= (candidate+1)*mn**2
            strength[pass_variance & pass_floor] = candidate
    center = np.clip(5*((40*total+mn)//(2*mn)), 1, 99).astype(np.int64)
    fallback = (total == 0) | (total == mn) | (n == 1)
    return np.where(fallback, 50, strength*center), np.where(fallback, 50, strength*(100-center))


def mixed_n_prior(x, n, cap):
    """Compute exact rational peer moments when sample sizes vary across lines."""
    m = len(x) - 1
    sizes = [int(i) for i in n]
    rates = [Fraction(int(count), size) for count, size in zip(x, sizes)]
    noises = [r*(1-r)/(size-1) if size > 1 else 0 for r,size in zip(rates,sizes)]
    total, squares, noise = sum(rates), sum(r*r for r in rates), sum(noises)
    singletons = sizes.count(1)
    prior_a, prior_b = [], []
    for rate, err, size in zip(rates,noises,sizes):
        avg = (total-rate)/m
        if avg in (0,1) or singletons > (size == 1):
            prior_a.append(50)
            prior_b.append(50)
            continue
        var = (squares - rate**2 - m*avg**2)/(m-1) - (noise-err)/m
        var = max(var, Fraction(1, 1_000_000))
        concentration = avg*(1-avg)/var - 1
        strength = max(k for k in (2,4,8,16) if k == 2 or k <= min(cap,concentration))
        center = max(1,min(99,5*int(20*avg+Fraction(1,2))))
        prior_a.append(strength*center)
        prior_b.append(strength*(100-center))
    return prior_a, prior_b


def prior(x, n, cap):
    """Exact peer-only Beta parameters as integer hundredths, along the last axis."""
    x = np.asarray(x, dtype=np.int64)
    n = np.asarray(n, dtype=np.int64)
    if x.shape[-1] < 3:
        weak = np.full_like(x, 50)
        return weak, weak
    if np.all(n == n.flat[0]):
        return equal_n_prior(x, int(n.flat[0]), cap)
    size = x.shape[-1]
    sizes = np.broadcast_to(n, x.shape).reshape(-1,size)
    a, b = np.empty_like(x), np.empty_like(x)
    for i, (counts, totals) in enumerate(zip(x.reshape(-1,size), sizes)):
        a.reshape(-1,size)[i], b.reshape(-1,size)[i] = mixed_n_prior(counts, totals, cap)
    return a, b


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
