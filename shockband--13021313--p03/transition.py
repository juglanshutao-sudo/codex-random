"""Expected coverage, width and interval score of a finite rolling Gaussian rank."""
import argparse
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import erfc, roots_legendre
from scipy.stats import binom

from shockband import DAYS, PRIOR, SCENARIOS, Z95, design, quantile_rank

@lru_cache(maxsize=4)
def grid(nodes):
    """Gauss-Legendre nodes on [0,30]; the largest standard deviation is 3."""
    u, w = roots_legendre(nodes)
    return 15 * (1 + u), 15 * w


@lru_cache(maxsize=4096)
def expected(window, high_count, current_scale, nodes=256):
    """Two-scale calibration mixture. Q is the kth ascending absolute residual."""
    if not 0 <= high_count <= window or current_scale not in (1, 3):
        raise ValueError("calibration requires two scales (1 or 3)")
    x, weights = grid(nodes)
    low_survival = erfc(x / np.sqrt(2))
    high_survival = erfc(x / (3 * np.sqrt(2)))
    # Q <= x iff at most w-k of the w calibration residuals exceed x.
    allowed = window - (quantile_rank(window) + 1)
    old_n = window - high_count
    # Sum probability Q > x directly. This avoids subtracting almost equal
    # numbers for large x, where Q's CDF is near one.
    a = np.arange(min(old_n, allowed) + 1)[:, None]
    q_survival = binom.sf(allowed, old_n, low_survival)
    q_survival += np.sum(binom.pmf(a, old_n, low_survival)
                         * binom.sf(allowed - a, high_count, high_survival), axis=0)
    y_survival = low_survival if current_scale == 1 else high_survival
    y_density = (np.sqrt(2 / np.pi) / current_scale
                 * np.exp(-0.5 * (x / current_scale)**2))
    coverage = weights @ (y_density * q_survival)
    width = 2 * (weights @ q_survival)
    # E[(Y-Q)+] = integral P(Y>x) P(Q<=x) dx, with Y=|forecast error|.
    penalty = 20 * (weights @ (y_survival * (1-q_survival)))
    return float(coverage), float(width), float(width+penalty)


def exact_rows():
    for scenario in SCENARIOS:
        _, calendar, scale = design(scenario)
        for name, window, fixed in [
            ("fixed49",49,True), ("fixed199",199,True), ("rolling19",19,False),
            ("rolling49",49,False), ("rolling199",199,False), ("calendar49",49,False)
        ]:
            multiplier = calendar if name == "calendar49" else np.ones_like(calendar)
            normalized = scale / multiplier
            high = np.concatenate(([0],np.cumsum(normalized == 3)))
            for day in range(DAYS):
                t = PRIOR + day
                end = PRIOR if fixed else t
                count = int(high[end]-high[end-window])
                cov, width, score = expected(window, count, normalized[t])
                yield (scenario,day,name,cov,width*multiplier[t],score*multiplier[t])
        # At Gaussian optimum the two width terms cancel the -q * tail in IS.
        for day, sigma in enumerate(scale[PRIOR:]):
            score = 40 * sigma * np.exp(-Z95**2/2) / np.sqrt(2*np.pi)
            yield (scenario,day,"oracle",.9,2*Z95*sigma,score)


def write_curve(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8") as f:
        out=csv.writer(f,lineterminator="\n")
        out.writerow(("scenario","day","method","coverage","width","score"))
        out.writerows(exact_rows())


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True, help="new curve CSV path")
    write_curve(p.parse_args().output)
