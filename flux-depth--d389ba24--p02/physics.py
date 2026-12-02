"""1-D homogeneous heat conduction. SI for all physics, temperature rise in K."""
from dataclasses import dataclass
import numpy as np
from scipy.linalg import toeplitz
from scipy.sparse import diags
from scipy.sparse.linalg import factorized
from scipy.special import erfc

K, ALPHA = 16., 4e-6
DT, N = .5, 60
DEPTHS = (.0005, .0015, .004)


def step_response(times, depth, k=K, alpha=ALPHA):
    """Temperature rise for a step of 1 W/m² on a semi-infinite half-space."""
    times = np.asarray(times, dtype=float)
    if depth < 0 or min(k, alpha) <= 0 or np.any(times < 0):
        raise ValueError("Expected positive material properties, nonnegative times and depth")
    result = np.zeros_like(times)
    positive = times > 0
    root = np.sqrt(alpha * times[positive])
    z = depth / (2 * root)
    result[positive] = (2 * root / np.sqrt(np.pi) * np.exp(-z*z) - depth * erfc(z)) / k
    return result


def observation_matrix(depth, n=N, dt=DT):
    """q[j] holds over [j*dt,(j+1)*dt); observations at right endpoints."""
    weights = np.diff(step_response(np.arange(n + 1) * dt, depth))
    return toeplitz(weights, np.r_[weights[0], np.zeros(n-1)])


def heat_flux(kind, t):
    if kind == "smooth":
        return 4000 * np.exp(-.5 * ((t-13)/3.5)**2)
    if kind == "plateau":
        return 3600*((t >= 4.25) & (t < 14.75)) + 1500*((t >= 16) & (t < 24.5))
    if kind == "pulse":
        return 4000*((t >= 9.125) & (t < 9.875)) + 3000*((t >= 18.5) & (t < 19))
    if kind == "constant":
        return np.full_like(t, 4000.)
    raise ValueError("Unknown source waveform")


def simulate(kind, depths=DEPTHS, *, dx=.00025, substeps=16):
    """Finite-volume cell temperatures with backward Euler; fixed 0 K rise at 0.1 m."""
    cells = round(.1 / dx)
    dx = .1 / cells
    x = (np.arange(cells) + .5) * dx
    if min(depths) < x[0] or max(depths) > x[-1]:
        raise ValueError("Sensor outside interpolable cell centers")
    small_dt = DT / substeps
    diffusion = ALPHA * small_dt / dx**2
    main = np.full(cells, 1 + 2 * diffusion)
    main[0] = 1 + diffusion  # specified flux at the left face
    main[-1] = 1 + 3 * diffusion  # Dirichlet temperature a half cell away
    side = np.full(cells - 1, -diffusion)
    advance = factorized(diags((side, main, side), (-1, 0, 1), format="csc"))
    q = heat_flux(kind, (np.arange(substeps*N) + .5) * small_dt)
    state = np.zeros(cells)
    observed = []
    for i, value in enumerate(q):
        state[0] += value * ALPHA * small_dt / (K * dx)
        state = advance(state)
        if (i+1) % substeps == 0:
            observed.append(np.interp(depths, x, state))
    return q.reshape(N, substeps).mean(axis=1), np.asarray(observed).T


@dataclass
class Estimate:
    flux: np.ndarray
    tuning: float


class Inversion:
    """Cache singular vectors once per sensor. Filters use observations and noise only."""
    def __init__(self, matrix):
        self.a = matrix
        self.u, self.s, self.vt = np.linalg.svd(matrix, full_matrices=False)
        self.rank = int(np.sum(self.s > self.s[0]*max(matrix.shape)*np.finfo(float).eps))

    def solve(self, observed, sigma):
        if sigma < 0 or not np.isfinite(sigma) or not np.all(np.isfinite(observed)):
            raise ValueError("Expected finite observations and finite nonnegative noise")
        c = self.u.T @ observed
        s = self.s[:self.rank]
        scaled = c[:self.rank] / s
        base = self.vt[:self.rank].T @ scaled
        target = 1.05 * np.sqrt(len(c)) * sigma
        tails = np.sqrt(np.r_[np.cumsum(c[::-1]**2)[::-1], 0])
        eligible = np.where(tails[:self.rank+1] <= target)[0]
        cut = int(eligible[0]) if len(eligible) else self.rank
        trunc = self.vt[:cut].T @ scaled[:cut]
        # Solve discrepancy in lambda/smax; include all resolvable components.
        from scipy.optimize import brentq
        rat = s / self.s[0]
        def discrepancy(beta):
            residual = c[:self.rank] * (beta**2 / (rat**2 + beta**2))
            return np.hypot(np.linalg.norm(residual), tails[self.rank]) - target
        if target >= tails[0]:
            beta, ridge = np.inf, np.zeros_like(base)
        elif discrepancy(0.) >= 0:
            beta, ridge = 0., base
        else:
            high = 1.
            while discrepancy(high) < 0:
                high *= 2
            beta = brentq(discrepancy, 0., high, xtol=1e-24)
            ridge = self.vt[:self.rank].T @ (scaled * rat**2 / (rat**2 + beta**2))
        return {"ls": Estimate(base, self.rank), "tsvd": Estimate(trunc, cut),
                "ridge": Estimate(ridge, beta*self.s[0])}
