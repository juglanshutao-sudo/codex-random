"""Gaussian simultaneous coverage on a prespecified straight-line segment."""
from functools import lru_cache
import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import betainc, betaincinv
from scipy.stats import norm, t


def constants(df, level):
    if not df > 0 or not 0 < level < 1:
        raise ValueError("positive residual df and a confidence level strictly in (0,1) required")
    if math.isinf(df):
        return float(norm.isf((1-level)/2)), math.sqrt(-2*math.log1p(-level))
    if level < .5:
        u = betaincinv(.5,df/2,level)
        point = math.sqrt(df*u/(1-u))
    else:
        point = float(t.isf((1-level)/2,df))
    whole = math.sqrt(df*math.expm1(-2*math.log1p(-level)/df))
    return point, whole


def arc_width(lo, hi):
    if math.isnan(lo) or math.isnan(hi) or lo > hi or lo == hi and math.isinf(lo):
        raise ValueError("ordered interval with at least one finite x is required")
    # atan2 of the 2D normalized dot and cross products also resolves tiny
    # direction differences far along the same side of the predictor axis.
    if lo == hi:
        return 0.
    if lo == -math.inf:
        return math.pi if hi == math.inf else math.atan2(1,-hi)
    if hi == math.inf:
        return math.atan2(1,lo)
    l, h = math.hypot(1,lo), math.hypot(1,hi)
    dot = 1/l*(1/h)+(lo/l)*(hi/h)
    if lo < 0 < hi:
        sine = (hi/h)/l-(lo/l)/h
    else:
        sine = ((hi-lo)/h)/l
    return math.atan2(sine,dot)


def _mass(c, df, width, tail):
    if c == 0 or math.isinf(c):
        return float((c == 0) == tail)
    if width == 0:
        if math.isinf(df):
            return float(2*norm.sf(c) if tail else math.erf(c/math.sqrt(2)))
        if tail:
            return float(2*t.sf(c,df))
        return float(betainc(.5,df/2,(c/math.hypot(math.sqrt(df),c))**2))

    def radial(u):
        v = c/math.cos(u)
        if math.isinf(df):
            log_sf = -.5*v*v
        else:
            log_sf = -.5*df*math.log1p(v*v/df)
        return math.exp(log_sf) if tail else -math.expm1(log_sf)

    value = width/math.pi*radial(0)
    if width < math.pi:
        gap = (math.pi-width)/2
        extra = quad(radial,0,gap,epsabs=1e-14,epsrel=1e-12)[0]
        value += 2/math.pi*extra
    return min(1.,max(0.,value))


def coverage(c, df, width):
    if c < 0 or math.isnan(c) or not df > 0 or not 0 <= width <= math.pi:
        raise ValueError("invalid critical value, residual degrees of freedom or angle width")
    return _mass(c,df,width,False)


@lru_cache(maxsize=256)
def calibrated(df, level, width):
    """The smallest constant attaining level, bracketed by pointwise and WH."""
    point, whole = constants(df,level)
    if not 0 <= width <= math.pi:
        raise ValueError("domain angle must be between zero and pi")
    if width == 0:
        return point
    if width == math.pi:
        return whole
    # Solve in the smaller tail to retain precision at high confidence.
    def residual(c):
        if level > .5:
            return (1-level)-_mass(c,df,width,True)
        return _mass(c,df,width,False)-level

    if residual(point) >= 0:
        return point
    if residual(whole) <= 0:
        return whole
    return brentq(residual,point,whole,xtol=np.finfo(float).tiny,rtol=1e-14)
