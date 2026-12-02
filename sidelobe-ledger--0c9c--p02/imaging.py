"""Periodic, scalar, gridded point-source interferometry. Coordinates are (y, x)."""
from dataclasses import dataclass
from itertools import permutations

import numpy as np
from scipy.ndimage import maximum_filter

N = 64
SHAPE = (N, N)
CENTER = N // 2
GAIN = .15
MAX_ITER = 600


def baselines(count, seed, alias=False):
    """Choose one member of each conjugate pair, excluding DC and Nyquist."""
    v, u = np.mgrid[-15:16, -15:16]
    pool = (np.hypot(v, u) <= 15) & ((v > 0) | ((v == 0) & (u > 0)))
    if alias:
        pool &= (u % 2 == 0)
    choices = np.column_stack((v[pool], u[pool]))
    rng = np.random.default_rng(np.random.SeedSequence([15637, seed]))
    return choices[rng.permutation(len(choices))[:count]]


def visibility(uv, positions, fluxes):
    return np.exp(-2j * np.pi / N * (uv @ np.asarray(positions).T)) @ fluxes


def dirty_map(uv, values):
    grid = np.zeros(SHAPE, dtype=complex)
    v, u = uv.T
    grid[v, u] = values
    grid[-v, -u] = np.conj(values)
    return np.fft.ifft2(grid).real * (N*N / (2*len(uv)))


def observe(uv, positions, fluxes, sigma, seed):
    signal = visibility(uv, positions, fluxes)
    rng = np.random.default_rng(np.random.SeedSequence([29143, seed]))
    re, im = rng.standard_normal((2, len(uv)))
    noise = sigma * np.sqrt(len(uv)) * (re + 1j*im)
    return dirty_map(uv, signal + noise), signal + noise


def beams(uv):
    psf = np.fft.fftshift(dirty_map(uv, np.ones(len(uv))))
    # Match the second derivative tensor at the dirty beam's central maximum.
    moment = (2*np.pi/N)**2 * (uv.T @ uv) / len(uv)
    axes = np.indices(SHAPE).transpose(1, 2, 0) - CENTER
    quad = np.einsum("...i,ij,...j->...", axes, moment, axes)
    return psf, np.exp(-.5*quad)


@dataclass
class Reconstruction:
    model: np.ndarray
    residual: np.ndarray
    restored: np.ndarray
    steps: int
    capped: bool


def clean(dirty, psf, restoring, threshold):
    model = np.zeros(SHAPE)
    residual = dirty.copy()
    steps = 0
    while steps < MAX_ITER:
        point = np.unravel_index(np.argmax(np.abs(residual)), SHAPE)
        peak = residual[point]
        if abs(peak) <= threshold:
            break
        component = GAIN * peak
        model[point] += component
        shift = tuple(int(i) - CENTER for i in point)
        residual -= component * np.roll(psf, shift, axis=(0, 1))
        steps += 1
    smooth = np.fft.ifft2(np.fft.fft2(model) * np.fft.fft2(np.fft.ifftshift(restoring))).real
    return Reconstruction(model, residual, smooth + residual, steps,
                          steps == MAX_ITER and np.max(np.abs(residual)) > threshold)


def distance(a, b):
    delta = np.abs(np.subtract(a, b))
    return float(np.linalg.norm(np.minimum(delta, N-delta)))


def extract(image, sigma):
    peaks = (image == maximum_filter(image, size=3, mode='wrap')) & (image >= 5*sigma)
    candidates = sorted(map(tuple, np.argwhere(peaks)), key=lambda p: (-image[p], p))
    catalog = []
    for pos in candidates:
        if all(distance(pos, old) >= 2 for old, _ in catalog):
            catalog.append((pos, float(image[pos])))
            if len(catalog) == 2:
                break
    return catalog


def score(positions, fluxes, catalog):
    """Prefer the most matched sources, then total distance. Missed flux = zero."""
    best_key, best = None, []
    for ordering in permutations(range(len(positions)), min(len(positions), len(catalog))):
        # With a single truth and two detections either candidate may be valid.
        for picks in permutations(range(len(catalog)), len(ordering)):
            pairs = [(i, j, distance(positions[i], catalog[j][0])) for i, j in zip(ordering, picks)]
            pairs = [(i, j, d) for i, j, d in pairs if d <= 1.25]
            key = (-len(pairs), sum(d for _, _, d in pairs))
            if best_key is None or key < best_key:
                best_key, best = key, pairs
    measurements = [(False, 0., np.nan) for _ in positions]
    for i, j, d in best:
        measurements[i] = (True, catalog[j][1], d)
    return measurements, len(catalog)-len(best)
