"""Radial line integrals, regularized inversion and synthetic reference shells."""
from dataclasses import dataclass
from math import erf, pi, sqrt

import numpy as np


def grid(n, radius=1.0):
    if not isinstance(n, int) or not 4 <= n <= 512:
        raise ValueError("grid must contain 4..512 annuli")
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be positive and finite")
    edges = np.linspace(0, radius, n + 1)
    return edges, (edges[:-1] + edges[1:]) / 2


def chords(edges, rays):
    # Use (r-b)(r+b) to avoid subtracting two squares near a tangent.
    half = np.sqrt(np.maximum((edges[None, :] - rays[:, None]) *
                              (edges[None, :] + rays[:, None]), 0.0))
    return 2 * np.diff(half, axis=1)


def peel(a, data):
    """Outside-in back substitution; supports one or several RHS columns."""
    x = np.zeros_like(data, dtype=float)
    for i in reversed(range(len(a))):
        x[i] = (data[i] - a[i, i+1:] @ x[i+1:]) / a[i, i]
    return x


class Inversion:
    def __init__(self, n, radius, lambdas):
        self.edges, self.rays = grid(n, radius)
        self.a = chords(self.edges, self.rays)
        self.d = np.diff(np.eye(n), axis=0)
        self.operators = {}
        self.penalties = {}
        scale = np.linalg.norm(self.a, 2) / np.linalg.norm(self.d, 2)
        eye = np.eye(n)
        for lam in lambdas:
            if lam < 0 or not np.isfinite(lam):
                raise ValueError("lambda must be finite and nonnegative")
            self.penalties[lam] = lam * scale
            if lam == 0:
                self.operators[lam] = peel(self.a, eye)
            else:
                augmented = np.vstack([self.a, self.penalties[lam] * self.d])
                targets = np.vstack([eye, np.zeros_like(self.d)])
                self.operators[lam] = np.linalg.lstsq(augmented, targets, rcond=None)[0]

    def solve(self, data, lam):
        y = np.asarray(data, dtype=float)
        if y.shape != self.rays.shape or not np.isfinite(y).all():
            raise ValueError("one finite projection is required for every ray")
        return peel(self.a, y) if lam == 0 else self.operators[lam] @ y

    def noise_gain(self, lam):
        """RMS density SD per unit independent projection SD."""
        return np.linalg.norm(self.operators[lam], 'fro') / sqrt(len(self.rays))


@dataclass
class Shell:
    truth: np.ndarray
    clean: np.ndarray
    locations: tuple


def make_shell(n, width, separation=0, refine=32):
    edges, rays = grid(n)
    if not np.isfinite(width) or width <= 0 or refine < 2:
        raise ValueError("positive shell width and refinement >= 2 required")
    if separation < 0 or separation > n-3:
        raise ValueError("shell separation outside radial support")
    left = n//2 - separation//2
    locations = (left, left + separation) if separation else (left,)
    fine = np.linspace(0, 1, n*refine + 1)
    fine_centers = (fine[:-1] + fine[1:]) / 2
    density = np.zeros_like(fine_centers)
    truth = np.zeros(n)
    sigma = width / n
    for k in locations:
        center = rays[k]
        density += np.exp(-0.5*((fine_centers-center)/sigma)**2)
        # Exact interval mean of the continuous Gaussian by its antiderivative.
        primitive = np.array([erf((r-center)/(sqrt(2)*sigma)) for r in edges])
        truth += sigma*sqrt(pi/2)*n*np.diff(primitive)
    return Shell(truth, chords(fine, rays) @ density, locations)


def noise_vector(n, seed):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([n, seed]))).standard_normal(n)


def resolved(profile, locations, tolerance=1, min_gap=2, min_drop=0.2):
    """Position-aware detector with strict local maxima and a positive lower peak."""
    if len(locations) != 2:
        raise ValueError("two reference shell positions required")
    peaks = np.flatnonzero((profile[1:-1] > profile[:-2]) &
                           (profile[1:-1] > profile[2:])) + 1
    near = [peaks[np.abs(peaks-k) <= tolerance] for k in locations]
    for p in near[0]:
        for q in near[1]:
            if q-p < min_gap:
                continue
            lower = min(profile[p], profile[q])
            if lower > 0 and np.min(profile[p+1:q]) <= (1-min_drop)*lower:
                return True
    return False


def rmse(a, b):
    return float(np.sqrt(np.mean((a-b)**2)))
