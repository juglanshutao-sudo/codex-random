"""Dimensionless symmetric regular solution, including the discrete feasible set."""
from dataclasses import dataclass
from math import isfinite, log
import numpy as np
from scipy.optimize import brentq
from scipy.special import logit, xlogy

EPS = np.finfo(float).eps
TINY = np.nextafter(0.0, 1.0)


def validate(chi, nodes, x=None):
    if not isfinite(chi) or abs(chi) > 30:
        raise ValueError("chi must be finite and in [-30, 30]")
    if not 3 <= nodes <= 100001:
        raise ValueError("nodes must be in [3, 100001]")
    if x is not None and not (0 <= x <= 1):
        raise ValueError("bulk mole fraction must be in [0, 1]")


def centered_energy(x, chi):
    """f(x) - f(1/2), computed before adding the large common energy origin."""
    x = np.asarray(x, dtype=float)
    m = 2 * x - 1
    z = m * m
    # Around the critical point the entropy's quadratic term cancels the enthalpy.
    poly = np.polynomial.polynomial.polyval(z, [1 / (2*k*(2*k-1)) for k in range(2, 10)])
    series = z * ((2 - chi) / 4 + z * poly)
    entropy = xlogy(x, x) + xlogy(1 - x, 1 - x)
    direct = entropy + log(2) - chi * z / 4
    return np.where(abs(m) < 0.10, series, direct)


@dataclass(frozen=True)
class Boundaries:
    binodal: float
    spinodal: float


def boundaries(chi):
    if chi <= 2:
        return None
    delta = chi - 2
    spin = 1 / (chi * (1 + np.sqrt(delta / chi)))
    if delta <= 0.02:
        # atanh(m)/m − 1, with the trivial m=0 root analytically divided away.
        def residual(m):
            if m < 0.08:
                z = m*m
                return z * np.polynomial.polynomial.polyval(z, [1/(2*k+1) for k in range(1, 10)]) - delta/2
            return np.arctanh(m)/m - 1 - delta/2
        m = brentq(residual, 0, 0.3, xtol=TINY, rtol=4*EPS)
        left = (1 - m) / 2
    else:
        left = brentq(lambda x: logit(x) + chi * (1 - 2*x), TINY, spin, xtol=TINY, rtol=4*EPS)
    return Boundaries(float(left), float(spin))


class Hull:
    def __init__(self, chi, nodes):
        validate(chi, nodes)
        self.chi = chi
        self.nodes = nodes
        self.grid = np.linspace(0, 1, nodes)
        self.energy = centered_energy(self.grid, chi)
        stack = []
        for i in range(nodes):
            while len(stack) >= 2:
                a, b = stack[-2:]
                # Uniform grid: compare successive slopes without division.
                if (self.energy[b]-self.energy[a])*(i-b) < (self.energy[i]-self.energy[b])*(b-a):
                    break
                stack.pop()
            stack.append(i)
        self.indices = np.array(stack)
        self.vertices = self.grid[self.indices]
        jumps = np.flatnonzero(np.diff(self.indices) > 1)
        self.gap = tuple(map(float, self.vertices[jumps[0]:jumps[0]+2])) if jumps.size else None
        self.ref = boundaries(chi)

    def bulk(self, x):
        validate(self.chi, self.nodes, x)
        position = np.searchsorted(self.vertices, x, side="right")
        j = min(max(position, 1), len(self.vertices)-1)
        a, b = self.vertices[j-1:j+1]
        ea, eb = self.energy[self.indices[j-1:j+1]]
        grid = self._mixture(x, a, b, ea, eb, True)
        bnd = self.ref
        local = "stable"
        if bnd and bnd.binodal < x < 1 - bnd.binodal:
            local = "metastable"
            if bnd.spinodal < x < 1 - bnd.spinodal:
                local = "unstable"
            elif x in (bnd.spinodal, 1-bnd.spinodal):
                local = "spinodal"
            a, b = bnd.binodal, 1-bnd.binodal
            ea = float(centered_energy(a, self.chi))
            continuous = self._mixture(x, a, b, ea, ea, False)
        else:
            continuous = self._single(x)
            if self.chi == 2 and x == 0.5:
                local = "critical"
        return {"chi": self.chi, "nodes": self.nodes, "bulk": x, "homogeneous_state": local,
                "grid": grid, "continuous": continuous}

    def _single(self, x):
        return {"phases": 1, "x_left": x, "x_right": None, "fraction_left": 1.,
                "fraction_right": 0., "f_hom": self._absolute(x), "f_equilibrium": self._absolute(x),
                "gain": 0., "mass_residual": 0.}

    def _absolute(self, x):
        if x in (0, 1):
            return 0.
        return float(centered_energy(x, self.chi)) + self.chi/4 - log(2)

    def _mixture(self, x, a, b, ea, eb, discrete):
        right = (x-a)/(b-a)
        left = 1-right
        chord = left*ea + right*eb
        hom = float(centered_energy(x, self.chi))
        gain = float(hom - chord)
        if discrete and (x == a or x == b or gain <= 16*EPS*max(abs(hom), abs(chord), TINY)):
            return self._single(x)
        return {"phases": 2, "x_left": float(a), "x_right": float(b),
                "fraction_left": float(left), "fraction_right": float(right),
                "f_hom": self._absolute(x), "f_equilibrium": float(chord) + self.chi/4 - log(2),
                "gain": gain, "mass_residual": float(abs(left*a + right*b - x))}

    def summary(self):
        b = self.ref.binodal if self.ref else None
        s = self.ref.spinodal if self.ref else None
        a, z = self.gap or (None, None)
        width = 2*(s-b) if self.ref else 0.
        return dict(chi=self.chi, nodes=self.nodes, binodal_left=b, binodal_right=1-b if self.ref else None,
                    spinodal_left=s, spinodal_right=1-s if self.ref else None, grid_left=a, grid_right=z,
                    grid_status="resolved" if self.gap else ("unresolved" if self.ref else "single"),
                    endpoint_error=max(abs(a-b),abs(z-(1-b))) if self.gap and self.ref else None,
                    missed_width=width, missed_fraction=width/(1-2*b) if self.ref else None)
