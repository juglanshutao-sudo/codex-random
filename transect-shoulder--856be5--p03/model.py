"""Single-observer, two-sided line transects. Width and distances in metres."""
from dataclasses import dataclass
from fractions import Fraction
from math import erf, exp, inf, isfinite, pi, sqrt

import numpy as np


@dataclass(frozen=True)
class Survey:
    length: float = 80
    width: float = 100
    density: float = 30
    sigma: float = 50
    g0: float = 0.65

    def __post_init__(self):
        for name in ("length", "width", "sigma"):
            value = getattr(self, name)
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not isfinite(self.density) or self.density < 0:
            raise ValueError("density must be finite and nonnegative")
        if not 0 <= self.g0 <= 1:
            raise ValueError("g0 must lie in [0,1]")


def simulate(survey, seed):
    rng = np.random.default_rng(seed)
    population = rng.poisson(2 * survey.length * survey.width / 1000 * survey.density)
    x = rng.uniform(0, survey.length, population)
    y = rng.uniform(-survey.width, survey.width, population)
    p = survey.g0 * np.exp(-0.5 * np.square(y / survey.sigma))
    return x, y, p, rng.random(population) < p


def half_width(width, sigma):
    if sigma == inf:
        return width
    z = width / sigma
    if z < 0.001:
        return width * (1 - z*z/6 + z**4/40)
    return sigma * (sqrt(pi/2) * erf(z / sqrt(2)))


def moment(t):
    """E[(Y/w)^2] under density proportional to exp(-t*(Y/w)^2)."""
    if t < 0.001:
        return 1/3 - (4/45)*t + (8/945)*t*t
    norm = sqrt(pi/t) * erf(sqrt(t)) / 2
    return (1 - exp(-t)/norm)/(2*t)


def fit(distances, length, width):
    if not isfinite(width) or width <= 0 or not isfinite(length) or length <= 0:
        raise ValueError("length and width must be finite and positive")
    y = np.asarray(distances, dtype=float)
    if y.ndim != 1 or not np.all(np.isfinite(y) & (y >= 0) & (y <= width)):
        raise ValueError("distance_m must be finite and in [0,width_m]")
    n = len(y)
    area = 2 * length * (width/1000)
    if area == 0 or not isfinite(area):
        raise ValueError("survey area is outside the numerical range")
    base = n / area
    result = dict(n=n, status="empty", sigma_m=None, esw_m=None,
                  strip_per_km2=base, corrected_per_km2=0.0)
    if not n:
        return result
    scale = float(np.max(y))
    if scale == 0:
        return dict(result, status="all_center", corrected_per_km2=None)
    rms = scale * sqrt(float(np.mean(np.square(y/scale))))
    q = (rms/width)**2
    flat = q >= 1/3
    near_flat_gap = None
    if abs(q - 1/3) < 1e-8:
        # Near a zero score, compare the exact binary inputs before taking roots.
        squares = sum(Fraction.from_float(float(v)) ** 2 for v in y)
        scaled_width = n * Fraction.from_float(float(width)) ** 2
        difference = Fraction(1, 3) - squares / scaled_width
        flat = difference <= 0
        if not flat:
            near_flat_gap = float(difference)
    if flat:
        status, sigma = "flat", inf
    elif near_flat_gap is not None:
        # Invert 1/3-moment(t) = 4t/45 - 8t²/945 + O(t³).
        linear = near_flat_gap * 45/4
        t = linear + (2/21)*linear*linear
        status, sigma = "interior", width/sqrt(2*t)
    elif rms/width < 0.04:
        # Above 25 standard deviations truncation is below float precision.
        status, sigma = "interior", rms
    else:
        lo, hi = 0.0, 1/(2*q)
        for _ in range(65):
            mid = (lo + hi)/2
            if moment(mid) > q:
                lo = mid
            else:
                hi = mid
        status, sigma = "interior", width/sqrt(lo+hi)
    if sigma == 0:
        raise ValueError("estimated width is below the numerical range")
    esw = half_width(width, sigma)
    effective_area = 2 * length * (esw / 1000)
    if effective_area == 0 or not isfinite(effective_area) or not isfinite(n / effective_area):
        raise ValueError("corrected density is outside the numerical range")
    return dict(result, status=status, sigma_m=None if sigma == inf else sigma,
                esw_m=esw, corrected_per_km2=n/effective_area)


def observed_loglik(y, survey):
    """Poisson intensity per metre of unsigned perpendicular distance."""
    rate = 2 * survey.length * survey.density * survey.g0 / 1000
    if rate == 0:
        return -inf if len(y) else 0.0
    return float(-rate * half_width(survey.width, survey.sigma)
                 + len(y)*np.log(rate) - 0.5*np.sum(np.square(y/survey.sigma)))
