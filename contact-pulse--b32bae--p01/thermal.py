"""One-dimensional, unit-area, cell-centred finite volumes; temperatures above ambient."""
import numpy as np
from scipy.linalg import eigh_tridiagonal, solve_banded


def validate(c, *, side=None, times_required=True):
    """External fits validate just their selected design and measured time axis."""
    simulating = side is None
    for name in ("thickness_m", "conductivity_W_mK", "capacity_J_m3K"):
        a = np.asarray(c[name], dtype=float)
        if a.shape != (2,) or not (np.isfinite(a) & (a > 0)).all():
            raise ValueError(f"{name}: need two positive finite numbers")
    L, D = c["thickness_m"]
    probe_names = ("same_probes_m", "cross_probes_m") if simulating else (side+"_probes_m",)
    for name in probe_names:
        x = np.array(c[name], dtype=float)
        if x.shape != (2,) or not ((x >= 0) & (x <= L+D) & (x != L)).all() or x[0] == x[1]:
            raise ValueError(f"{name}: two distinct probes inside slab, away from jump")
        if x[0] >= L or ((x[1] < L) != (name == "same_probes_m")):
            raise ValueError(f"{name}: check requested layer assignments")
    if times_required:
        t = np.asarray(c["times_s"], dtype=float)
        if t.ndim != 1 or len(t) < 2 or not np.isfinite(t).all() or t[0] <= 0 or not (np.diff(t)>0).all():
            raise ValueError("times_s: two or more strictly increasing positive times")
    for key in ("flux_W_m2","sigma_K","R_search_max"):
        if not np.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f"{key}: positive finite number required")
    if type(c["cells_per_layer"]) is not int or c["cells_per_layer"] < 2:
        raise ValueError("cells_per_layer: integer >= 2 required")
    if not simulating:
        return
    if not np.isfinite(c["weak_flux_W_m2"]) or c["weak_flux_W_m2"] <= 0:
        raise ValueError("weak_flux_W_m2: positive finite number required")
    for key in ("R_m2K_W","B_m2K_W"):
        if not np.isfinite(c[key]) or c[key] < 0:
            raise ValueError(f"{key}: nonnegative finite number required")
    if c["R_m2K_W"] >= c["R_search_max"]:
        raise ValueError("R_search_max must exceed the simulated contact resistance")
    for key in ("truth_cells_per_layer","repeats","seed"):
        lower = 2 if "cells" in key else (1 if key == "repeats" else 0)
        if type(c[key]) is not int or c[key] < lower:
            raise ValueError(f"{key}: integer >= {lower} required")


class Slab:
    def __init__(self, c, n, x, times):
        L, D = c["thickness_m"]
        dx = np.repeat(np.array([L, D])/n, n)
        k = np.repeat(c["conductivity_W_mK"], n)
        self.mass = dx*np.repeat(c["capacity_J_m3K"], n)
        self.root = np.sqrt(self.mass)
        self.half = dx/(2*k)
        self.n = n
        self.t = np.array(times)
        self.centres = np.cumsum(dx) - dx/2
        self.probe = np.zeros((len(x), 2*n))
        self.hot_resistance = np.zeros(len(x))
        self.cool_probe_indices = []
        self.cool_face_fraction = []
        for j, p in enumerate(x):
            if p < dx[0]/2:
                self.probe[j,0] = 1.
                self.hot_resistance[j] = (dx[0]/2-p)/k[0]
                continue
            distance_to_cool_face = L+D-p
            if distance_to_cool_face < dx[-1]/2:
                self.probe[j,-1] = 1.
                self.cool_probe_indices.append(j)
                self.cool_face_fraction.append(2*distance_to_cool_face/dx[-1])
                continue
            start = 0 if p < L else n
            centres = self.centres[start:start+n]
            i = start + np.clip(np.searchsorted(centres,p)-1, 0, n-2)
            w = (p-self.centres[i])/dx[i]
            self.probe[j,i:i+2] = [1-w,w]

    def network(self, r, b):
        resistance = self.half[1:]+self.half[:-1]
        resistance[self.n-1] += r
        g = 1/resistance
        end = 1/(self.half[-1]+b)
        diagonal = (np.r_[0,g]+np.r_[g,end])/self.mass
        off = -g/(self.root[1:]*self.root[:-1])
        return diagonal, off, end

    def modes(self, r, b):
        diagonal, off, end = self.network(r,b)
        eig, vec = eigh_tridiagonal(diagonal, off, lapack_driver="stev")
        return eig, vec, end

    def observation_weights(self,b):
        if not self.cool_probe_indices:
            return self.probe
        weights = self.probe.copy()
        # Robin face T = B * flux; interpolate from that face to the last centre.
        weights[self.cool_probe_indices,-1] = (
            b+self.half[-1]*np.array(self.cool_face_fraction))/(b+self.half[-1])
        return weights

    def response(self, r, b, q):
        eig, vec, _ = self.modes(r,b)
        forcing = vec[0]*q/self.root[0]
        factors = -np.expm1(-self.t[:,None]*eig)/eig
        return (factors*forcing) @ ((self.observation_weights(b)/self.root) @ vec).T + q*self.hot_resistance

    def balance(self, r, b, q):
        eig, vec, end = self.modes(r,b)
        forcing = vec[0]*q/self.root[0]
        decay = np.exp(-self.t[:,None]*eig)
        state = ((1-decay)/eig*forcing) @ vec.T / self.root
        rate = (decay*forcing) @ vec.T / self.root
        return rate @ self.mass + end*state[:,-1] - q

    def backward_euler(self,r,b,q,dt,stop):
        diagonal, off, _ = self.network(r,b)
        band = np.array([np.r_[0, dt*off], 1+dt*diagonal, np.r_[dt*off,0]])
        load = np.zeros(len(diagonal))
        load[0] = dt*q/self.root[0]
        y = np.zeros_like(load)
        for _ in range(round(stop/dt)):
            y = solve_banded((1,1), band, y+load)
        return self.observation_weights(b) @ (y/self.root) + q*self.hot_resistance
