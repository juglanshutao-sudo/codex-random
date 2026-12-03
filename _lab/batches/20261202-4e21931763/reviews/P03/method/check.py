"""Recalculate optical metrics from archived data without importing project algorithms."""
import csv
from pathlib import Path
import sys
import numpy as np


def design(step):
    t = np.deg2rad(np.arange(4)*step)
    return np.column_stack((np.ones(4), np.cos(t), np.sin(t)))


def phases(data, deg):
    beta = np.linalg.lstsq(design(deg), data, rcond=None)[0]
    return np.angle(beta[1] - 1j*beta[2])


def err(phi, truth):
    return np.angle(np.exp(1j*(phi - truth)))


def rmse(e):
    return np.sqrt(np.mean(np.square(e)))


root = Path(sys.argv[1])
rows = list(csv.DictReader((root/'sweep.csv').open()))
fine = np.linspace(60, 120, 601)
# Last row of U^T directly spans the one residual dimension in each four-exposure fit.
left = np.array([np.linalg.svd(design(s), full_matrices=True)[0][:, -1] for s in fine])
deltas, gains, full_gains, h2, flats = [], [], [], set(), 0
with np.load(root/'raw_sweep.npz') as f:
    clean, white, true = (f[t] for t in ['clean', 'white', 'truth_rad'])
for r in rows:
    step, span, noise, h = (float(r[k]) for k in ['step','span','noise','harmonic'])
    b, n = int(r['base_id']), int(r['noise_id'])
    y = (clean[b] + noise*white[n]).reshape(4, -1)
    truth = true[b].ravel()
    nominal = y[0]-y[2] + 1j*(y[3]-y[1])
    mask = np.abs(nominal) >= .18
    assert mask.sum() == int(r['valid_pixels'])
    errors = {'fixed': err(np.angle(nominal), truth), 'known': err(phases(y, step), truth)}
    profile = np.mean((left @ y)**2, axis=1)
    if r['step_hat_deg']:
        hat = float(r['step_hat_deg'])
        delta = abs(hat - fine[np.argmin(profile)])
        deltas.append(delta)
        assert delta < .051
        ls = design(hat)
        residual = y - ls @ np.linalg.lstsq(ls, y, rcond=None)[0]
        residual_rms = np.sqrt(np.mean(np.sum(residual**2, axis=0)))
        assert abs(residual_rms - float(r['profile_residual_rms'])) < 1e-13
        errors['shared'] = err(phases(y, hat), truth)
        if step != 90 and span == 4.8 and h == 0 and noise == .01:
            gains.append(rmse(errors['fixed'][mask]) - rmse(errors['shared'][mask]))
            full_gains.append(rmse(errors['fixed']) - rmse(errors['shared']))
        if noise == 0 and span <= .12 and h > 0 and abs(hat - step) >= 5 and residual_rms < .01:
            h2.add((step, span, h))
    else:
        flats += 1
        assert np.max(profile) < 1e-25
    for key, errors_of_method in errors.items():
        assert abs(rmse(errors_of_method[mask])-float(r[key+'_rmse_rad'])) < 1e-13
        assert abs(np.quantile(abs(errors_of_method[mask]),.95)-float(r[key+'_p95_rad'])) < 1e-13
print("rows", len(rows), "flat rows", flats, "largest distance to 0.1-deg SVD grid winner", max(deltas))
print("H1 rows", len(gains), "masked minimum gain", min(gains), "full-field minimum gain", min(full_gains))
print("H2 unique configurations", len(h2), sorted(h2))
