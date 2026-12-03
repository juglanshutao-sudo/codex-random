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
    max_error_over_peak_bound: float
    forward_method: str


def shell_envelope(rays, centers, sigma, resolution):
    """Bound each LOS integral using monotonicity between Gaussian edge extrema."""
    lo = np.zeros_like(rays)
    hi = np.zeros_like(rays)
    offsets = np.arange(-10*resolution, 10*resolution+1) / resolution
    for c in centers:
        # Include both ends of the physical support and the exact maximum at c.
        edges = np.unique(np.clip(np.r_[0., 1., c + sigma*offsets], 0., 1.))
        density = np.exp(-0.5*((edges-c)/sigma)**2)
        left, right = density[:-1], density[1:]
        for start in range(0, len(rays), 32):
            group = slice(start, start+32)
            a = chords(edges, rays[group])
            lo[group] += a @ np.minimum(left, right)
            hi[group] += a @ np.maximum(left, right)
    return lo, hi


def make_shell(n, width, separation=0, refine=32):
    edges, rays = grid(n)
    if not np.isfinite(width) or not .001 <= width <= n:
        raise ValueError(f"supported shell width is [0.001, {n}] grid cells")
    if not isinstance(refine, int) or not 2 <= refine <= 128:
        raise ValueError("radial refinement must be an integer from 2 to 128")
    if not isinstance(separation, int) or separation < 0 or separation > n-3:
        raise ValueError("shell separation outside radial support")
    left = n//2 - separation//2
    locations = (left, left + separation) if separation else (left,)
    centers = rays[list(locations)]
    truth = np.zeros(n)
    sigma = width / n
    for center in centers:
        primitive = np.array([erf((r-center)/(sqrt(2)*sigma)) for r in edges])
        truth += sigma*sqrt(pi/2)*n*np.diff(primitive)

    # The preregistered midpoint generator is retained whenever its result meets
    # the independent enclosure. Narrow shells start directly from local bounds.
    candidate = None
    if width >= .65:
        fine = np.linspace(0, 1, n*refine + 1)
        mid = (fine[:-1] + fine[1:])/2
        density = sum(np.exp(-0.5*((mid-center)/sigma)**2) for center in centers)
        candidate = np.concatenate([chords(fine, rays[i:i+32]) @ density
                                    for i in range(0, n, 32)])
    for resolution in (64, 128, 256, 512):
        low, high = shell_envelope(rays, centers, sigma, resolution)
        def bound(y):
            return float(np.max(np.maximum(high-y, y-low))/np.max(low))
        if candidate is not None and bound(candidate) <= .009:
            return Shell(truth, candidate, locations, bound(candidate), "annular-midpoints")
        enclosed = (low+high)/2
        if bound(enclosed) <= .009:
            return Shell(truth, enclosed, locations, bound(enclosed), "shell-envelope")
    raise ValueError("unable to certify projection accuracy within 0.9% of peak")


def noise_vector(n, seed):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([n, seed]))).standard_normal(n)


def peak_diagnosis(profile, locations, tolerance=1, min_gap=2, min_drop=0.2):
    """Report the best positioned peak pair and its actual inter-peak valley."""
    profile = np.asarray(profile, dtype=float)
    if profile.ndim != 1 or len(profile) < 4 or not np.isfinite(profile).all():
        raise ValueError("diagnosis requires at least four finite density values")
    if (len(locations) != 2 or not all(isinstance(k,(int,np.integer)) for k in locations)
            or not 0 <= locations[0] < locations[1] < len(profile)):
        raise ValueError("candidate indices must be distinct, ascending and inside the profile")
    if tolerance < 0 or min_gap < 2 or not 0 <= min_drop <= 1:
        raise ValueError("invalid peak window, separation or relative drop")
    peaks = np.flatnonzero((profile[1:-1] > profile[:-2]) &
                           (profile[1:-1] > profile[2:])) + 1
    left, right = [[int(p) for p in peaks if abs(p-k) <= tolerance] for k in locations]
    count = len(set(left+right))
    report = dict(candidate_indices=[int(k) for k in locations], local_peaks=peaks.tolist(),
                  left_window_peaks=left, right_window_peaks=right, window_peak_count=count,
                  pair=None, valley_index=None, valley_value=None, lower_peak=None,
                  valley_drop_fraction=None, resolved=False)
    if count == 0:
        return dict(report, reason='no_window_peak')
    if count == 1:
        return dict(report, reason='one_window_peak')
    if not left or not right:
        return dict(report, reason='empty_candidate_window')
    pairs = [(p,q) for p in left for q in right if q-p >= min_gap]
    if not pairs:
        return dict(report, reason='insufficient_peak_separation')
    candidates = []
    for p,q in pairs:
        lower = float(min(profile[p], profile[q]))
        if lower <= 0:
            continue
        k = p+1+int(np.argmin(profile[p+1:q]))
        valley = float(profile[k])
        passed = valley <= (1-min_drop)*lower
        drop = 1-valley/lower
        # Prefer a passing pair, then the deepest relative valley. Break ties by
        # distance to the specified centers and finally the smaller peak indices.
        score = (passed, drop, -abs(p-locations[0])-abs(q-locations[1]), -p, -q)
        candidates.append((score, p, q, k, lower, valley))
    if not candidates:
        return dict(report, reason='nonpositive_lower_peak')
    score, p, q, k, lower, valley = max(candidates)
    passed, drop = score[:2]
    return dict(report, pair=[p,q], valley_index=k, valley_value=valley,
                lower_peak=lower, valley_drop_fraction=drop, resolved=bool(passed),
                reason='resolved' if passed else 'shallow_valley')


def resolved(profile, locations, tolerance=1, min_gap=2, min_drop=0.2):
    return peak_diagnosis(profile, locations, tolerance, min_gap, min_drop)['resolved']


def rmse(a, b):
    return float(np.sqrt(np.mean((a-b)**2)))
