"""Continuous-time far-end response of a passive RC ladder (ohm, pF, ns)."""
from dataclasses import dataclass
from math import log

import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.optimize import brentq


def components(stages, taper, load_pf):
    """Allocate fixed intrinsic R and C budgets; add the load to the last node."""
    powers = np.arange(stages)
    r = np.power(float(taper), powers)
    c = np.power(float(taper), -powers)
    resistances = 1000 * r / r.sum()
    capacitances = c / c.sum()
    capacitances[-1] += load_pf
    return resistances, capacitances


@dataclass
class Response:
    elmore_ns: float
    rates: np.ndarray      # dimensionless decay rates, for time / E
    weights: np.ndarray    # coefficients of the terminal voltage deficit

    def volts(self, time_over_elmore):
        if time_over_elmore == 0:
            return 0.0
        return float(1.0 - self.weights @ np.exp(-self.rates * time_over_elmore))

    def crossing_ns(self, fraction):
        if not 0 < fraction < 1:
            raise ValueError("crossing fraction must lie strictly between zero and one")
        # Expand from a fixed fraction of E. The published E bound is not imposed.
        upper = 0.25
        while self.volts(upper) < fraction:
            upper *= 2
        root = brentq(lambda u: self.volts(u) - fraction, 0, upper, xtol=1e-14)
        return root * self.elmore_ns

    def measures(self):
        t10, t50, t90 = (self.crossing_ns(p) for p in (0.1, 0.5, 0.9))
        single = log(2) * self.elmore_ns
        return {
            "elmore_ns": self.elmore_ns, "ln2_elmore_ns": single,
            "t10_ns": t10, "t50_ns": t50, "t90_ns": t90,
            "elmore_rel_error": self.elmore_ns / t50 - 1,
            "ln2_elmore_rel_error": single / t50 - 1,
            "slowest_pole_share": 1.0 / self.rates[0],
            "pole_sum_rel_residual": float(abs(np.sum(1.0 / self.rates) - 1.0)),
        }


def response(resistance_ohm, capacitance_pf):
    r = np.asarray(resistance_ohm, dtype=float) / 1000  # kΩ × pF = ns
    c = np.asarray(capacitance_pf, dtype=float)
    if r.ndim != 1 or c.shape != r.shape or r.size == 0:
        raise ValueError("provide equal-length, non-empty R and C lists")
    if not (np.isfinite(r).all() and np.isfinite(c).all() and (r > 0).all() and (c > 0).all()):
        raise ValueError("all resistances and capacitances must be finite and positive")
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        elmore = float(r @ np.cumsum(c[::-1])[::-1])
        if not np.isfinite(elmore) or elmore <= 0:
            raise ValueError("component scale is outside floating-point range")
        # C^(-1/2) G C^(-1/2); G is stamped once per series resistor.
        g = 1 / r
        diagonal = g.copy()
        diagonal[:-1] += g[1:]
        root_c = np.sqrt(c)
        rates, eigenvectors = eigh_tridiagonal(
            diagonal / c * elmore,
            -g[1:] / root_c[:-1] / root_c[1:] * elmore,
        )
        if not (rates > 0).all() or abs(np.sum(1 / rates) - 1) > 1e-7:
            raise ValueError("pole resolution lost at this component contrast")
        weights = eigenvectors[-1] * (eigenvectors.T @ root_c) / root_c[-1]
        if not np.isfinite(weights).all() or abs(weights.sum() - 1) > 1e-7:
            raise ValueError("terminal modal weights lost precision at this component contrast")
    return Response(elmore, rates, weights)
