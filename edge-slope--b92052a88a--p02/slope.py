"""Conditional first-derivative estimators for a fixed one-dimensional design."""
from dataclasses import dataclass
from math import erfc, hypot, isfinite, sqrt

import numpy as np


class DesignError(ValueError):
    """No identifiable, numerically dependable estimate for this design."""


@dataclass
class Stencil:
    method: str
    target: float
    radius: float
    rank: int
    condition: float
    kernel: np.ndarray
    weights: np.ndarray

    @property
    def gain(self):
        return hypot(*self.weights)

    def estimate(self, y):
        values = np.asarray(y, dtype=float)
        if values.shape != self.weights.shape or not np.isfinite(values).all():
            raise ValueError("y must be finite and match the shape of x")
        # Center responses for invariance to constant offsets in finite precision.
        anchor = values[np.argmax(self.kernel)]
        with np.errstate(over="ignore", invalid="ignore"):
            result = float(self.weights @ (values - anchor))
            if not isfinite(result):
                centered = values.astype(np.longdouble) - anchor
                result = float(self.weights.astype(np.longdouble) @ centered)
        if not isfinite(result):
            raise DesignError("estimated slope exceeds finite numerical range")
        return result


def design(x, target):
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all():
        raise DesignError("x must contain at least two finite positions")
    if not np.isfinite(target) or not x.min() <= target <= x.max():
        raise DesignError("target must be finite and inside the observed domain")
    return x


def local(x, target, degree, *, k=None, radius=None):
    x = design(x, target)
    if degree not in (1, 2):
        raise DesignError("degree must be 1 or 2")
    if (k is None) == (radius is None):
        raise DesignError("select exactly one of k and radius")
    with np.errstate(over="ignore"):
        delta = x - target
    distances = np.abs(delta)
    if k is not None:
        if not isinstance(k, (int, np.integer)) or not 2 <= k <= len(x):
            raise DesignError("k must be an integer from 2 to the sample count")
        radius = np.partition(distances, k-1)[k-1]
    if not np.isfinite(radius) or radius <= 0:
        raise DesignError("zero or nonfinite radius")
    active = distances < radius
    if len(np.unique(x[active])) <= degree:
        raise DesignError(f"degree {degree} needs {degree+1} distinct positive-weight positions")
    u = delta[active] / radius
    kernel = np.zeros(len(x))
    kernel[active] = (1 - np.abs(u)**3)**3
    root = np.sqrt(kernel[active])
    matrix = root[:, None] * np.vander(u, degree + 1, increasing=True)
    left, s, right_t = np.linalg.svd(matrix, full_matrices=False)
    rank = int(np.sum(s > s[0] * max(matrix.shape) * np.finfo(float).eps))
    condition = float(s[0]/s[-1]) if s[-1] else float("inf")
    if rank != degree+1 or condition > 1e10:
        raise DesignError(f"weighted design is ill-conditioned or rank deficient (rank={rank}, cond={condition:.5g})")
    weights = np.zeros(len(x))
    with np.errstate(over="ignore"):
        weights[active] = ((right_t[:, 1]/s) @ left.T) * root / radius
    if not 0 < hypot(*weights) < float("inf"):
        raise DesignError("derivative weights exceed finite numerical range")
    return Stencil(f"local-{degree}", target, float(radius), rank, condition, kernel, weights)


def secant(x, target):
    x = design(x, target)
    sites = np.unique(x)
    if len(sites) < 2:
        raise DesignError("secant requires two distinct positions")
    if target == sites[0]:
        lo, hi = sites[:2]
    elif target == sites[-1]:
        lo, hi = sites[-2:]
    else:
        lo, hi = sites[sites < target][-1], sites[sites > target][0]
    weights = np.zeros(len(x))
    # Average replicate observations independently at each of the two sites.
    lo, hi = float(lo), float(hi)
    gap = hi-lo
    scale = 1.
    if not isfinite(gap):
        # Opposite endpoints can have a gap > max-float while its reciprocal
        # and both distances from an interior target remain representable.
        gap, scale = hi/2 - lo/2, .5
    weights[x == lo] = -(scale / int(np.sum(x == lo))) / gap
    weights[x == hi] = (scale / int(np.sum(x == hi))) / gap
    radius = max(abs(target-lo), abs(hi-target))
    if not 0 < hypot(*weights) < float("inf") or not isfinite(radius):
        raise DesignError("secant exceeds finite numerical range")
    return Stencil("secant", target, radius, 2, 1.,
                   (weights != 0).astype(float), weights)


def risk(stencil, truth, derivative, sigma):
    if not np.isfinite(sigma) or sigma < 0 or not np.isfinite(derivative):
        raise ValueError("sigma must be finite and nonnegative, derivative finite")
    mean = stencil.estimate(truth)
    bias = mean - derivative
    sd = sigma * stencil.gain
    if abs(derivative) < 1e-8:
        sign_error = None
    elif sd == 0:
        product = np.sign(derivative) * mean
        sign_error = 1. if product < 0 else .5 if product == 0 else 0.
    else:
        sign_error = .5 * erfc(np.sign(derivative) * mean / (sd * sqrt(2.)))
    return dict(mean=mean, bias=bias, sd=sd, variance=sd**2, mse=bias**2 + sd**2,
                sign_error=sign_error, oracle_bias=0., oracle_variance=sd**2)


def design_curve(a):
    return 1 - (1 - np.arange(33)/32)**a


def curve(x):
    d = np.asarray(x) - 1.
    return d*(.24 + d*(1.4 + .35*d))


def derivative(t):
    d = t-1.
    return .24 + 2.8*d + 1.05*d*d


def replicate_uncertainty(stencil, x, y):
    """Estimate slope sampling SD from independent within-position replicates."""
    x, y = np.asarray(x), np.asarray(y,dtype=float)
    ids = np.argsort(x,kind="stable")
    groups = np.split(ids,np.flatnonzero(np.diff(x[ids].astype(np.longdouble)) != 0)+1)
    sites = []
    missing = []
    for idx in groups:
        weight_norm = hypot(*stencil.weights[idx])
        if weight_norm == 0:
            continue
        site = float(x[idx[0]])
        if len(idx)<2:
            missing.append(site)
            continue
        # Multiply response residuals by slope weights before taking a norm.
        # Extended intermediate precision avoids losing a representable product
        # solely because the variance in response units is too large to square.
        responses = y[idx].astype(np.longdouble)
        offset = responses-responses[0]
        residual = offset-offset.mean()
        weighted = residual*np.longdouble(weight_norm)/sqrt(len(idx)-1)
        component = hypot(*weighted)
        if not isfinite(component):
            return dict(status="unavailable",reason="site uncertainty exceeds finite numerical range")
        sites.append(dict(x=site,replicates=len(idx),component_sd=component))
    if missing:
        return dict(status="unavailable",reason="need two observations at every site with nonzero derivative weight",
                    missing_positions=missing)
    sd = hypot(*(site["component_sd"] for site in sites))
    if not isfinite(sd):
        return dict(status="unavailable",reason="combined uncertainty exceeds finite numerical range")
    return dict(status="ok",estimated_sd=sd,sites=sites)
