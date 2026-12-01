"""Known-covariance confidence sets for a ratio of Gaussian means."""
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

Z95 = NormalDist().inv_cdf(.975)
NAMES = np.array(["bounded", "disconnected", "all", "left_ray", "right_ray"])
BOUNDED, DISCONNECTED, ALL, LEFT_RAY, RIGHT_RAY = range(5)


@dataclass
class RatioSet:
    kind: np.ndarray
    lower: np.ndarray
    upper: np.ndarray

    @property
    def names(self):
        return NAMES[self.kind]

    def contains(self, ratio):
        between = (self.lower <= ratio) & (ratio <= self.upper)
        outside = (ratio <= self.lower) | (ratio >= self.upper)
        return np.where(self.kind == DISCONNECTED, outside, between)


def standardized(x, y, sx, sy, corr, z):
    sx, sy, corr, z = map(np.longdouble, (sx, sy, corr, z))
    if not np.isfinite([sx, sy, corr, z]).all() or min(sx, sy, z) <= 0 or abs(corr) >= 1:
        raise ValueError("require finite positive sx, sy, z and correlation strictly between −1 and 1")
    x, y = np.broadcast_arrays(np.asarray(x, dtype=np.longdouble), np.asarray(y, dtype=np.longdouble))
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("mean estimates must be finite")
    return x/sx, y/sy, sy/sx, corr, z


def fieller(x, y, *, sx=1, sy=1, corr=0, z=Z95):
    x, y, scale, corr, z = standardized(x, y, sx, sy, corr, z)
    # In standardized ratio t, invert A*t² - 2*M*t + C <= 0.
    a = (x-z)*(x+z)
    m = x*y - z*z*corr
    c = (y-z)*(y+z)
    disc = z*z*((y-corr*x)**2 + (1-corr)*(1+corr)*a)
    split = (a < 0) & (disc > 0)
    rooted = (a > 0) | split
    # Avoid loss of the small root when M and sqrt(discriminant) nearly cancel.
    q = m + np.copysign(np.sqrt(np.maximum(disc, 0)), m)
    with np.errstate(divide='ignore', invalid='ignore'):
        root1 = q/a
        root2 = c/q
        boundary = c/(2*m)
    lower = np.where(rooted, np.minimum(root1, root2), -np.inf)
    upper = np.where(rooted, np.maximum(root1, root2), np.inf)
    left = (a == 0) & (m < 0)
    right = (a == 0) & (m > 0)
    kind = np.select([a > 0, split, left, right], [BOUNDED, DISCONNECTED, LEFT_RAY, RIGHT_RAY], default=ALL)
    return RatioSet(kind, np.where(right, boundary, lower)*scale,
                    np.where(left, boundary, upper)*scale)


def delta(x, y, *, sx=1, sy=1, corr=0, z=Z95):
    x, y, scale, corr, z = standardized(x, y, sx, sy, corr, z)
    with np.errstate(divide='ignore', invalid='ignore'):
        ratio = y/x
        radius = z*np.hypot(ratio-corr, np.sqrt((1-corr)*(1+corr)))/np.abs(x)
        return (np.where(x == 0, np.nan, ratio-radius)*scale,
                np.where(x == 0, np.nan, ratio+radius)*scale)
