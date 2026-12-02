"""V3 phase coherence, missing-observation forecasts and conditional updates."""
import argparse
from pathlib import Path

import numpy as np

from experiment import HERE, rng, table
from resampling import METHODS, ancestor_indices

SEED, REPEATS, PHI = 20261202, 512, 0.9
HORIZONS = (0, 1, 4, 12)
FRACTIONS = (0., 0.25, 0.5, 0.75, 1.)


def initial_variance(n, layout, method):
    if method == "multinomial":
        return 3. / n
    if layout == "sorted":
        return 0.
    return 2. / n if method == "stratified" else (2 * float(layout) - 1)**2


def accumulated_variance(h, q):
    return q**2 * sum(PHI**(2*t) for t in range(h))


def posterior_mean(y, r):
    means = 20. + PHI**4 * (np.array([19., 23.]) - 20.)
    var = accumulated_variance(4, 0.35)
    log_mass = np.log([0.25, 0.75]) - (y - means)**2 / (2 * (var + r**2))
    mass = np.exp(log_mass - log_mass.max())
    updated = means + var / (var + r**2) * (y - means)
    return np.average(updated, weights=mass)


def layouts(n):
    for p in FRACTIONS:
        blocks = np.tile([23., 19.], (n//2, 1))
        blocks[:int(p * n/2)] = [19., 23.]
        yield str(p), blocks.ravel()
    yield "sorted", np.repeat([19., 23.], n//2)


def mse_and_se(errors):
    losses = errors**2
    return losses.mean(), losses.std(ddof=1) / np.sqrt(len(errors))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    with (table(out, "stress_forecasts.csv.gz", "n layout method q h rep error_C") as forecast_raw,
          table(out, "stress_forecast_cells.csv", "n layout method q h mse_C2 mcse_C2 analytic_C2 passes") as forecasts,
          table(out, "stress_updates.csv.gz", "n layout method r y rep error_C") as update_raw,
          table(out, "stress_update_cells.csv", "n layout method r y reference_C mse_C2 mcse_C2") as updates,
          table(out, "stress_phase_contrasts.csv", "n r y delta_mse_C2 paired_mcse_C2 low95_C2 high95_C2") as contrasts):
        for n in (16, 64):
            # Index rows by independent trials; child slots reuse innovations
            # across layouts/methods. The two noise regimes share standard shocks.
            uniforms = rng(SEED, 601, n).random((REPEATS, n))
            innovations = np.zeros_like(uniforms)
            shocks = {0: innovations.copy()}
            for h in range(1, max(HORIZONS) + 1):
                innovations = PHI * innovations + rng(SEED, 602, n, h).normal(size=uniforms.shape)
                if h in HORIZONS:
                    shocks[h] = innovations.copy()
            phase_losses = {}
            for layout, x in layouts(n):
                w = np.where(x == 19., 0.5, 1.5) / n
                for method in METHODS:
                    initial = x[ancestor_indices(w, uniforms, method)]
                    v0 = initial_variance(n, layout, method)
                    for q in (0., 0.35):
                        for h in HORIZONS:
                            particles = 20. + PHI**h * (initial - 20.) + q * shocks[h]
                            errors = particles.mean(axis=1) - (20. + 2. * PHI**h)
                            mse, se = mse_and_se(errors)
                            analytic = PHI**(2*h) * v0 + accumulated_variance(h, q) / n
                            passes = abs(mse - analytic) <= max(1e-12, 5 * se)
                            prefix = (n, layout, method, q, h)
                            forecasts.writerow((*prefix, mse, se, analytic, int(passes)))
                            forecast_raw.writerows((*prefix, i, err) for i, err in enumerate(errors))
                            if (q, h) != (0.35, 4):
                                continue
                            for r in (0.2, 0.8):
                                for y in (20., 22., 24.):
                                    ref = posterior_mean(y, r)
                                    loglik = -0.5 * ((particles-y)/r)**2
                                    weights = np.exp(loglik - loglik.max(axis=1, keepdims=True))
                                    error = np.average(particles, axis=1, weights=weights) - ref
                                    key = (n, layout, method, r, y)
                                    updates.writerow((*key, ref, *mse_and_se(error)))
                                    update_raw.writerows((*key, i, err) for i, err in enumerate(error))
                                    if method == "systematic" and layout in ("0.5", "1.0"):
                                        phase_losses[layout, r, y] = error**2
            for r in (0.2, 0.8):
                for y in (20., 22., 24.):
                    delta = phase_losses["1.0", r, y] - phase_losses["0.5", r, y]
                    center = delta.mean()
                    se = delta.std(ddof=1) / np.sqrt(REPEATS)
                    contrasts.writerow((n, r, y, center, se, center - 1.96*se, center + 1.96*se))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "evidence")
    run(parser.parse_args().out)
