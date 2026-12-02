"""Fixed-strike Asian calls with discrete equal-weight fixings under risk-neutral GBM."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.special import ndtr


@dataclass(frozen=True)
class Contract:
    spot: float = 100
    strike: float = 100
    rate: float = .03
    vol: float = .25
    years: float = 1
    fixings: int = 12

    def __post_init__(self):
        params = (self.spot, self.strike, self.rate, self.vol, self.years)
        if not all(math.isfinite(x) for x in params):
            raise ValueError("contract parameters must be finite")
        if min(self.spot, self.strike, self.years) <= 0 or self.vol < 0:
            raise ValueError("require spot, strike, years > 0 and volatility >= 0")
        if not isinstance(self.fixings, int) or self.fixings < 1:
            raise ValueError("fixings must be a positive integer")


def geometric_price(c):
    m = c.fixings
    mu = math.log(c.spot) + (c.rate - c.vol**2/2)*c.years*(m+1)/(2*m)
    var = c.vol**2*c.years*(m+1)*(2*m+1)/(6*m**2)
    discount = math.exp(-c.rate*c.years)
    if var == 0:
        return discount*max(math.exp(mu)-c.strike, 0)
    sd = math.sqrt(var)
    d2 = (mu-math.log(c.strike))/sd
    return float(discount*(math.exp(mu+var/2)*ndtr(d2+sd)-c.strike*ndtr(d2)))


def payoffs(c, normals, geometric=True):
    if normals.ndim != 2 or normals.shape[1] != c.fixings:
        raise ValueError("normal draws must have shape (paths, fixings)")
    dt = c.years / c.fixings
    increments = (c.rate - c.vol**2/2)*dt + c.vol*math.sqrt(dt)*normals
    logs = math.log(c.spot) + np.cumsum(increments, axis=1)
    discount = math.exp(-c.rate*c.years)
    a = discount * np.maximum(np.exp(logs).mean(axis=1) - c.strike, 0)
    if not geometric:
        return a
    g = discount * np.maximum(np.exp(logs.mean(axis=1)) - c.strike, 0)
    return a, g


def estimate(a, g, pilot, center):
    if a.ndim != 1 or a.shape != g.shape or not 2 <= pilot < len(a):
        raise ValueError("need equal payoff vectors and 2 <= pilot < paths")
    gp = g[:pilot]
    zero_variance = bool(np.max(gp) == np.min(gp))
    beta = 0.
    if not zero_variance:
        gc = gp - gp.mean()
        ac = a[:pilot] - a[:pilot].mean()
        beta = float((ac @ gc)/(gc @ gc))
    control = float((a[pilot:] - beta*(g[pilot:] - center)).mean())
    return control, beta, zero_variance


def bounded_estimate(a, g, pilot, center):
    """Independent-pilot OLS projected to [0, 2], with zero slope on constant controls."""
    if a.ndim != 1 or a.shape != g.shape or not 2 <= pilot < len(a):
        raise ValueError("need equal payoff vectors and 2 <= pilot < paths")
    gp = g[:pilot].astype(np.longdouble)
    span = gp.max() - gp.min()
    if span == 0:
        beta, event = 0., 'zero_variance'
    else:
        # Normalize before squaring; one subnormal positive control must not
        # masquerade as a constant pilot. Compare before dividing by tiny span.
        normalized = (gp - gp.min()) / span
        gc = normalized - normalized.mean()
        ap = a[:pilot].astype(np.longdouble)
        numerator = (ap - ap.mean()) @ gc
        denominator = (gc @ gc) * span
        if numerator < 0:
            beta, event = 0., 'lower'
        elif numerator > 2 * denominator:
            beta, event = 2., 'upper'
        else:
            beta, event = float(numerator / denominator), 'interior'
    value = float((a[pilot:] - beta*(g[pilot:] - center)).mean())
    return value, beta, event
