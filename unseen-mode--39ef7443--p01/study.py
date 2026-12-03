"""Sampling, exact observables and estimators for the unseen-mode experiment."""
from dataclasses import dataclass
from itertools import product
import math

import numpy as np
from scipy.special import logsumexp, ndtr
from vendor.psis import _psislw

LIMIT = .075
METHODS = ("raw", "clip", "psis")
OBSERVABLES = ("region", "smooth")


@dataclass(frozen=True)
class Cell:
    id: int
    label: str
    d: float
    p: float
    q: float
    n: int
    mu: float = .15
    sd: float = 1.05

    def __post_init__(self):
        if not (0.001 <= self.d <= 100 and 0 <= self.p <= 1 and 0 <= self.q <= 1):
            raise ValueError("require 0.001 <= d <= 100 and probabilities in [0, 1]")
        if not (32 <= self.n <= 100000 and math.isfinite(self.mu) and 0 < self.sd <= 100):
            raise ValueError("require N in [32,100000], finite mu and 0 < sd <= 100")


def grid():
    conditions = product((2, 5, 9), (.1, .35), (.0001, .01, .1), (256, 1024, 4096))
    cells = [Cell(i, "factorial", *args) for i, args in enumerate(conditions)]
    return cells + [Cell(54, "matched", 9, .35, .35, 1024, 0, 1),
                    Cell(55, "shifted", 2, 0, 0, 1024, .5, 1),
                    Cell(56, "narrow", 2, 0, 0, 1024, 0, .65)]


def lognormal(x, mu, sd):
    return -.5 * ((x - mu) / sd) ** 2 - math.log(sd * math.sqrt(2 * math.pi))


def logmix(a, b, prob_b):
    if prob_b == 0:
        return a
    if prob_b == 1:
        return b
    return np.logaddexp(math.log1p(-prob_b) + a, math.log(prob_b) + b)


def density_logs(x, cell, defense):
    secondary = lognormal(x, cell.d, 1)
    target = logmix(lognormal(x, 0, 1), secondary, cell.p)
    proposal = logmix(lognormal(x, cell.mu, cell.sd), secondary, cell.q)
    if defense:
        broad_sd = max(2, math.hypot(1, cell.d / 2))
        proposal = logmix(proposal, lognormal(x, cell.d / 2, broad_sd), defense)
    return target, proposal


def truths(cell):
    tail = (1 - cell.p) * ndtr(-cell.d / 2) + cell.p * ndtr(cell.d / 2)
    smooth = .5 * (1 + math.exp(-.5 * (2 * math.pi / cell.d) ** 2))
    return tail, smooth


def raw_and_clip(logw):
    w = np.exp(logw - logsumexp(logw))
    clipped = np.minimum(w, math.sqrt(len(w)) * w.mean())
    return w, clipped / clipped.sum()


def diagnostics(logw):
    n = len(logw)
    w, clipped = raw_and_clip(logw)
    ess = 1 / (n * np.dot(w, w))
    if np.ptp(logw) <= 1e-12:
        psis, k = w, np.nan
    else:
        cutoff = -int(np.ceil(min(n / 5, 3 * math.sqrt(n)))) - 1
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            smoothed, k = _psislw(logw.copy(), cutoff, math.log(np.finfo(float).tiny))
        psis = np.exp(smoothed)
        if not np.isfinite(psis).all() or not np.isfinite(k):
            psis, k = w, np.nan
    if not np.isfinite(k):
        state = "indeterminate"
    elif ess >= .5 and k < min(1 - 1 / math.log10(n), .7):
        state = "pass"
    else:
        state = "warn"
    return (w, clipped, psis), ess, k, state


def observable_matrix(x, d):
    return np.array([x > d / 2, .5 + .5 * np.cos(2 * np.pi * x / d)])


def trial(cell, rep, seed, defense=.05):
    if not (0 <= defense <= 1):
        raise ValueError("defensive fraction must lie in [0,1]")
    base_seq, direct_seq = np.random.SeedSequence([seed, cell.id, rep]).spawn(2)
    rng = np.random.default_rng(base_seq)
    secondary = rng.random(cell.n) < cell.q
    z = rng.standard_normal(cell.n)
    base_x = np.where(secondary, cell.d + z, cell.mu + cell.sd * z)
    u_defense = rng.random(cell.n)
    broad_x = cell.d / 2 + max(2, math.hypot(1, cell.d / 2)) * z
    rows = []
    for arm, eps in (("base", 0), ("defense", defense)):
        broad = u_defense < eps
        x = np.where(broad, broad_x, base_x)
        target, proposal = density_logs(x, cell, eps)
        weights, ess, k, state = diagnostics(target - proposal)
        measures = observable_matrix(x, cell.d)
        row = dict(cell=cell.id, rep=rep, arm=arm, latent=int((secondary & ~broad).sum()),
                   regional=int(measures[0].sum()), broad=int(broad.sum()), ess=ess,
                   k=k if np.isfinite(k) else "", status=state)
        for method, w in zip(METHODS, weights):
            for name, value in zip(OBSERVABLES, measures @ w):
                row[f"{method}_{name}"] = value
        rows.append(row)
    rng = np.random.default_rng(direct_seq)
    component = rng.random(cell.n) < cell.p
    x = rng.standard_normal(cell.n) + component * cell.d
    measures = observable_matrix(x, cell.d)
    rows.append(dict(cell=cell.id, rep=rep, arm="direct", latent=int(component.sum()),
                     regional=int(measures[0].sum()), broad=0, ess="", k="", status="na",
                     raw_region=measures[0].mean(), raw_smooth=measures[1].mean()))
    return rows
