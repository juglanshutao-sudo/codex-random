"""Continuous adiabatic slab solution and three record-only estimators."""
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import erfc

FO_HALF = 0.1388
FREQ = (np.pi * np.arange(1, 11))**2
SIGN = 2.0 * (-1.0)**np.arange(1, 11)


def impulse(fo):
    """Image expansion at early times avoids subtracting nearly equal numbers."""
    fo = np.asarray(fo, dtype=float)
    value = np.zeros_like(fo)
    early = (fo > 0) & (fo < 0.06)
    x = fo[early]
    for distance in (0.5, 1.5):
        value[early] += 2 * np.exp(-distance**2 / x) / np.sqrt(np.pi*x)
    late = fo >= 0.06
    value[late] = 1.0 + np.exp(-fo[late, None] * FREQ) @ SIGN
    return value


def primitive(fo):
    """Integral of impulse from 0 to Fo, including the causal extension."""
    fo = np.asarray(fo, dtype=float)
    value = np.zeros_like(fo)
    early = (fo > 0) & (fo < 0.06)
    x = fo[early]
    for distance in (0.5, 1.5):
        z = distance / np.sqrt(x)
        value[early] += 4 * (np.sqrt(x/np.pi)*np.exp(-z*z) - distance*erfc(z))
    late = fo >= 0.06
    value[late] = fo[late] - 1/6 - np.exp(-fo[late, None] * FREQ) @ (SIGN/FREQ)
    return value


def box(fo, width):
    fo = np.asarray(fo, dtype=float)
    if width == 0:
        return impulse(fo)
    # Narrow box relative to elapsed time: midpoint quadrature has O(width²)
    # error and avoids loss of significance in the antiderivative difference.
    narrow = (fo > 0) & (width < 1e-5 * fo)
    value = np.empty_like(fo)
    value[narrow] = impulse(fo[narrow] - 0.5 * width)
    x = fo[~narrow]
    value[~narrow] = (primitive(x) - primitive(x - width)) / width
    return value


def normalize(t, y):
    pre = y[t < 0]
    if len(pre) < 3 or len(y) < 12:
        raise ValueError("at least three pre-trigger samples and a plateau are required")
    # Earliest half of pre-trigger samples tolerates small clock errors.
    base = pre[:max(3, len(pre)//2)].mean()
    plateau = y[-max(3, len(y)//10):].mean()
    if plateau <= base:
        raise ValueError("terminal mean must exceed the baseline")
    return (y - base) / (plateau - base)


def half_crossing(t, y):
    hits = np.flatnonzero((t[1:] > 0) & (y[:-1] < .5) & (y[1:] >= .5))
    if not len(hits):
        return np.nan
    i = hits[0]
    return t[i] + (.5-y[i])*(t[i+1]-t[i])/(y[i+1]-y[i])


def estimates(t, y, thickness, width):
    """Seconds, mm, mm²/s. No truth, clean trace or trigger error is supplied."""
    norm = normalize(t, y)
    half = half_crossing(t, norm)
    onset = FO_HALF * thickness**2 / half if half > 0 else np.nan
    corrected = half - width/2
    centroid = FO_HALF * thickness**2 / corrected if corrected > 0 else np.nan
    # Bounds derived from acquisition duration and resolution, in rates α/L².
    lower = FO_HALF / (t[-1]*10)
    upper = FO_HALF * 10 / np.min(np.diff(t))
    def loss(log_rate):
        rate = np.exp(log_rate)
        residual = box(t * rate, width * rate) - norm
        return residual @ residual
    bounds = np.log([lower, upper])
    fit = minimize_scalar(loss, bounds=bounds, method="bounded", options={"xatol": 1e-7})
    rate = np.exp(fit.x)
    identifiable = fit.success and min(fit.x-bounds[0], bounds[1]-fit.x) > 1e-4
    return {"onset": onset, "centroid": centroid,
            "box_fit": rate * thickness**2 if identifiable else np.nan}

