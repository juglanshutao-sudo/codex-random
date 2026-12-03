"""Locate angular crossings independently of the dense eigensolver.

Work in units of eta and remove the scalar shift. The smallest eigenplane
is normal to the highest tridiagonal eigenvector whenever that root is simple.
"""
import math

from scipy.linalg import eigh_tridiagonal
from scipy.optimize import brentq


def normal_angle(inner, gap, phi):
    angle = math.radians(phi)
    _, vectors = eigh_tridiagonal([0., inner, inner+gap],
                                  [math.cos(angle), math.sin(angle)],
                                  select="i", select_range=(2,2))
    x,y,z = vectors[:,0]
    return math.degrees(math.atan2(math.hypot(x,y), abs(z)))


def crossing(inner, phi, threshold, lower, upper, missing=False):
    """Refine an observed first exceedance, preserving censoring."""
    if lower is None:
        return {"kind":"unresolved" if missing else "no-exceedance", "critical_ratio":None}
    if upper is None:
        return {"kind":"unresolved" if missing else "above-at-start", "critical_ratio":None}
    if missing:
        return {"kind":"unresolved", "critical_ratio":None}
    if phi == 0:
        # A level crossing. The angular observable is undefined exactly here.
        value = 2 / (math.hypot(inner, 2) + inner)
        kind = "degenerate-jump"
    elif phi == 90:
        value = 2 / math.tan(2*math.radians(threshold))
        kind = "analytic"
    else:
        # The dense data and tridiagonal oracle can straddle an endpoint
        # differently within roundoff, especially for a user-chosen threshold.
        func = lambda g: normal_angle(inner,g,phi) - threshold
        low_err, high_err = func(lower), func(upper)
        if abs(low_err) <= 1e-10:
            value = lower
        elif abs(high_err) <= 1e-10:
            value = upper
        else:
            value = brentq(func, lower, upper, xtol=2e-13, rtol=2e-14)
        kind = "tridiagonal-root"
    return {"kind":kind, "critical_ratio":value}
