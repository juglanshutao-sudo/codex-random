"""Shape measurements and domain-weighted accuracy for monotone interpolants."""
from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, PPoly
from scipy.special import expit


def fits(x, y):
    slopes = np.diff(y) / np.diff(x)
    return {
        "linear": PPoly(np.vstack((slopes, y[:-1])), x, extrapolate=False),
        "pchip": PchipInterpolator(x, y, extrapolate=False),
        "natural": CubicSpline(x, y, bc_type="natural", extrapolate=False),
    }


def geometry(curve, x, y):
    """Measure local range escape and global peak-to-later-trough loss."""
    y = np.asarray(y)
    # A constant derivative polynomial may report NaN for a whole zero interval.
    roots = curve.derivative().roots(extrapolate=False, discontinuity=False)
    events = np.unique(np.r_[x, roots[np.isfinite(roots)]])
    values = curve(events)
    segments = np.clip(np.searchsorted(x, events, side="right") - 1, 0, len(x)-2)
    left, right = y[segments], y[segments + 1]
    distance = np.maximum.reduce([values - np.maximum(left, right),
                                  np.minimum(left, right) - values,
                                  np.zeros_like(values)])
    escaped = int(np.argmax(distance))
    losses = np.maximum.accumulate(values) - values
    trough = int(np.argmax(losses))
    peak = int(np.argmax(values[:trough + 1]))
    return {"escape": float(distance[escaped]), "escape_x": float(events[escaped]),
            "drawdown": float(losses[trough]), "peak_x": float(events[peak]),
            "trough_x": float(events[trough])}


@lru_cache(maxsize=8)
def gauss_rule(order):
    return np.polynomial.legendre.leggauss(order)


def rms(curve, truth, breaks, order=16):
    nodes, weights = gauss_rule(order)
    half_widths = np.diff(breaks) / 2
    centers = (breaks[:-1] + breaks[1:]) / 2
    positions = centers[:, None] + half_widths[:, None] * nodes
    errors = curve(positions) - truth(positions)
    integral = half_widths @ (errors**2 @ weights)
    return float(np.sqrt(integral / (breaks[-1] - breaks[0])))


KNOT_COUNTS = (6, 10, 18)
JITTERS = (0., .2, .45)
SEEDS = range(24)
TOL = 1e-12


def smooth(x):
    return x + .12 * np.sin(2 * np.pi * x)


def sigmoid(x):
    lo, hi = expit(-18 * .55), expit(18 * .45)
    return (expit(18 * (x - .55)) - lo) / (hi - lo)


def plateau(x):
    return np.clip((x - .32) / .25, 0., 1.)


TRUTHS = {"smooth": smooth, "sigmoid": sigmoid, "plateau": plateau}


def knots(n, jitter, seed):
    x = np.linspace(0., 1., n)
    if jitter:
        rng = np.random.Generator(np.random.PCG64(seed))
        x[1:-1] += jitter * rng.uniform(-1., 1., n-2) / (n-1)
    return x


def trial(truth_name, n, jitter, seed, order=16):
    x = knots(n, jitter, seed)
    truth = TRUTHS[truth_name]
    y = truth(x)
    breaks = np.unique(np.r_[x, .32, .57]) if truth_name == "plateau" else x
    for name, curve in fits(x, y).items():
        yield {"truth": truth_name, "n": n, "jitter": jitter,
               "seed": seed if jitter else "", "method": name,
               "rms": rms(curve, truth, breaks, order),
               **geometry(curve, x, y)}


def registered_rows():
    for n in KNOT_COUNTS:
        for jitter in JITTERS:
            for seed in SEEDS if jitter else (0,):
                for name in TRUTHS:
                    yield from trial(name, n, jitter, seed)


def summarize(rows):
    from collections import defaultdict
    from statistics import median

    groups = defaultdict(list)
    for r in rows:
        groups[(r["truth"], r["n"], r["jitter"], r["method"])].append(r)
    cells = []
    medians = {}
    for (truth, n, jitter, method), members in groups.items():
        mid = median(row["rms"] for row in members)
        medians[(truth, n, jitter, method)] = mid
        cells.append({"truth": truth, "n": n, "jitter": jitter, "method": method,
                      "trials": len(members), "median_rms": mid,
                      "escape_trials": sum(row["escape"] > TOL for row in members),
                      "drawdown_trials": sum(row["drawdown"] > TOL for row in members)})
    shape = {}
    for method in ("linear", "pchip", "natural"):
        subset = [r for r in rows if r["method"] == method]
        shape[method] = {"trials": len(subset),
                         "escaped": sum(r["escape"] > TOL for r in subset),
                         "reversed": sum(r["drawdown"] > TOL for r in subset),
                         "max_escape": max(r["escape"] for r in subset),
                         "max_drawdown": max(r["drawdown"] for r in subset)}
    witness = max((r for r in rows if r["truth"] == "plateau" and r["method"] == "natural"),
                  key=lambda r: r["escape"])
    h1 = (all(max(shape[m]["max_escape"], shape[m]["max_drawdown"]) <= TOL
              for m in ("pchip", "linear")) and witness["escape"] > TOL)
    comparisons = []
    uniform_controls = []
    for n in KNOT_COUNTS:
        for jitter in JITTERS:
            a = medians[("smooth", n, jitter, "natural")]
            b = medians[("smooth", n, jitter, "pchip")]
            target = comparisons if jitter else uniform_controls
            target.append({"n": n, "jitter": jitter, "natural_median_rms": a,
                                "pchip_median_rms": b, "natural_lower": a < b})
    return {"rows": len(rows), "shape_tolerance": TOL, "shape": shape,
            "H1_supported_in_design": h1,
            "H2_supported_in_design": all(c["natural_lower"] for c in comparisons),
            "H2_including_uniform_controls": all(c["natural_lower"] for c in comparisons + uniform_controls),
            "H2_uniform_controls": uniform_controls,
            "H2_cells": comparisons, "largest_plateau_escape": witness}, cells
