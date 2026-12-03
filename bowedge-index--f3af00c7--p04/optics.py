"""One-internal-reflection angular flux and an instrument-aware peak estimator."""
from dataclasses import dataclass
from functools import cache
from math import ceil, exp, floor, isfinite, sqrt

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.signal import fftconvolve


def angle(b, n):
    return np.rad2deg(4 * np.arcsin(b / n) - 2 * np.arcsin(b))


def stationary(n):
    return sqrt((4 - n*n) / 3)


def edge(n):
    return float(angle(stationary(n), n))


def inverse(degrees):
    return brentq(lambda n: edge(n) - degrees, 1.00001, 1.99999, xtol=1e-14)


@cache
def fold_shift():
    # Derivative of the fold / Gaussian convolution with respect to inward offset z.
    def slope(z):
        def term(t):
            delta = t*t - z
            return delta * exp(-0.5 * delta**2)
        return quad(term, 0, 6, epsabs=1e-13)[0]
    return brentq(slope, 0, 2)


@dataclass(frozen=True)
class Acquisition:
    n: float
    sigma: float
    pixel: float = 0.025
    seed: int = 20261202
    phase: float = 0.0

    def __post_init__(self):
        if not 1.2 <= self.n <= 1.41:
            raise ValueError("n must be in [1.20, 1.41]")
        if not 0.025 <= self.sigma <= 2:
            raise ValueError("sigma_deg must be in [0.025, 2]")
        if not 0.01 <= self.pixel <= 1:
            raise ValueError("pixel_deg must be in [0.01, 1]")
        if not 0 <= self.phase < 1:
            raise ValueError("phase must be in [0, 1)")
        if self.seed < 0:
            raise ValueError("seed must be nonnegative")


def observe(a, level=2):
    if level not in (0, 1, 2):
        raise ValueError("level must be 0, 1 or 2")
    layers = 32768 << level
    # Bound internal angular spacing independently of the physical detector pitch.
    # The registered pixel uses exactly its original 4, 8 or 16 subdivisions.
    registered_step = 0.025 / (4 << level)
    sub = max(4 << level, ceil(a.pixel / registered_step), ceil(4 * a.pixel / a.sigma))
    step = a.pixel / sub
    first = floor(-9 * a.sigma / a.pixel - a.phase) - 1
    last = ceil((edge(a.n) + 9 * a.sigma) / a.pixel - a.phase) + 1
    start = (first + a.phase) * a.pixel
    bins = (last-first) * sub
    mass = np.zeros(bins)
    rng = np.random.default_rng(a.seed)
    cut = stationary(a.n)
    for lower, upper in ((0, cut), (cut, 1)):
        rings = np.linspace(lower, upper, layers+1)**2
        weights = np.diff(rings)
        b = np.sqrt(rings[:-1] + weights * rng.random(layers))
        index = np.floor((angle(b, a.n) - start) / step).astype(int)
        mass += np.bincount(index, weights, minlength=bins)

    offsets = np.arange(-ceil(8*a.sigma/step), ceil(8*a.sigma/step)+1)
    kernel = np.exp(-0.5 * (offsets * step / a.sigma)**2)
    blurred = np.maximum(0., fftconvolve(mass, kernel/kernel.sum(), mode="same"))
    flux = blurred.reshape(-1, sub).sum(axis=1) / a.pixel
    centers = (np.arange(first, last) + a.phase + 0.5) * a.pixel
    return centers, flux


def peak_triplet(x, y):
    idx = int(np.argmax(y))
    if idx == 0 or idx+1 == len(y):
        raise ValueError("peak outside measurable interior")
    left, mid, right = y[idx-1:idx+2]
    offset = (left - right) / (2 * (left - 2*mid + right))
    peak = x[idx] + offset * (x[idx+1]-x[idx])
    return float(peak), idx


def corrected_inversion(observed, assumed_sigma):
    if not isfinite(assumed_sigma) or not 0 <= assumed_sigma <= 8:
        raise ValueError("assumed_sigma_deg must be in [0, 8]")
    corrected = observed + fold_shift() * assumed_sigma
    return corrected, inverse(corrected)


def reduction(a, x, y, assumed_sigma=None):
    obs, i = peak_triplet(x, y)
    corrected, corrected_n = corrected_inversion(obs, a.sigma if assumed_sigma is None else assumed_sigma)
    baseline_n = inverse(obs)
    return dict(n=a.n, sigma_deg=a.sigma, pixel_deg=a.pixel, phase=a.phase, seed=a.seed,
                true_deg=edge(a.n), peak_deg=obs, corrected_deg=corrected,
                baseline_n=baseline_n, corrected_n=corrected_n,
                baseline_error=baseline_n-a.n, corrected_error=corrected_n-a.n,
                baseline_abs=abs(baseline_n-a.n), corrected_abs=abs(corrected_n-a.n),
                total_mass=float(y.sum()*a.pixel), max_center_deg=float(x[i]),
                flux_left=float(y[i-1]), flux_max=float(y[i]), flux_right=float(y[i+1]))
