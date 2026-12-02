"""Magnitude-only thermal inversion on a log-spaced physical search box."""
import csv
from pathlib import Path

import numpy as np

LENGTH = .16
CUTOFF = 5.991
SIGMA = .06
SAMPLES = {
    "plaster": (.45, 1.30),
    "masonry": (.90, 1.80),
    "fiber": (.23, .85),
}
DESIGNS = {
    "single": [24]*8,
    "repeat": [24]*4 + [24]*4,
    "near": [24]*4 + [18]*4,
    "wide": [24]*4 + [6]*4,
}


def log_amplitude(k, c, hours):
    """log(W/m²) for a 1 K drive; k in W/m/K, c in MJ/m³/K."""
    k, c, hours = (np.asarray(x, dtype=float) for x in (k, c, hours))
    if any(not np.all(np.isfinite(x) & (x > 0)) for x in (k, c, hours)):
        raise ValueError("k, c and period must be positive finite numbers")
    m = np.sqrt(2j*np.pi*c*1e6/(k*hours*3600))
    z = m*LENGTH
    # log|sinh z| using exp(-2z), stable at both large and small z.
    log_sinh = z.real - np.log(2.) + np.log(abs(np.expm1(-2*z)))
    return np.log(k*abs(m)) - log_sinh


def amplitude(k, c, hours):
    return np.exp(log_amplitude(k, c, hours))


class Grid:
    def __init__(self, size):
        if not 11 <= size <= 1001:
            raise ValueError("grid size must be between 11 and 1001")
        self.k = np.geomspace(.12, 1.8, size)
        self.c = np.geomspace(.35, 2.8, size)
        self.maps = {}

    def logflux(self, period):
        if period not in self.maps:
            self.maps[period] = log_amplitude(self.k[:, None], self.c[None, :], period)
        return self.maps[period]


def scores(grid, periods, y, sigma):
    periods = np.asarray(periods)
    y = np.asarray(y, dtype=float)
    if y.ndim != 1 or not len(y) or periods.shape != y.shape or not np.all(np.isfinite(y)):
        raise ValueError("expected one finite log amplitude per period")
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("noise sigma must be finite and positive")
    score = np.zeros((len(grid.k), len(grid.c)))
    for period in np.unique(periods):
        group = y[periods == period]
        mean = group.mean()
        score += len(group)*((grid.logflux(period)-mean)/sigma)**2
        score += np.sum(((group-mean)/sigma)**2)
    return score


def fit(grid, periods, y, sigma, heldout=3.):
    score = scores(grid, periods, y, sigma)
    i, j = np.unravel_index(score.argmin(), score.shape)
    minimum = score[i,j]
    delta = score-minimum
    keep = delta <= CUTOFF
    prediction = grid.logflux(heldout)
    lower, upper = prediction[keep].min(), prediction[keep].max()
    summary = dict(best_k=grid.k[i], best_c=grid.c[j], min_chi2=minimum,
                   area_fraction=keep.mean(), cells=int(keep.sum()),
                   heldout_min_log=lower, heldout_max_log=upper,
                   heldout_span=upper-lower, best_heldout_log=prediction[i,j],
                   k_edge=int(keep[0].any() or keep[-1].any()),
                   c_edge=int(keep[:,0].any() or keep[:,-1].any()))
    return summary, delta


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
