"""Independent checks over saved V3 observations and transparent numerical oracles."""
from collections import defaultdict
from pathlib import Path

import numpy as np

from audit import rows


def group_errors(root, file, columns):
    groups = defaultdict(list)
    for row in rows(root, file):
        key = tuple(row[c] for c in columns)
        assert int(row["rep"]) == len(groups[key])
        groups[key].append(float(row["error_C"]))
    assert all(len(sample) == 512 for sample in groups.values())
    return groups


def numerical_posterior(y, r):
    # Uniform-grid quadrature over the two-component mixture after four steps.
    grid = np.linspace(8., 34., 26001)
    variance = 0.
    for _ in range(4):
        variance = 0.9**2 * variance + 0.35**2
    pred = np.zeros_like(grid)
    for temp, prob in ((19., 0.25), (23., 0.75)):
        for _ in range(4):
            temp = 20. + 0.9*(temp - 20.)
        pred += prob * np.exp(-0.5*(grid-temp)**2 / variance)
    posterior = pred * np.exp(-0.5*((grid-y)/r)**2)
    return np.trapezoid(grid*posterior, grid) / np.trapezoid(posterior, grid)


def check(root):
    forecast_columns = ("n", "layout", "method", "q", "h")
    update_columns = ("n", "layout", "method", "r", "y")
    groups = group_errors(root, "stress_forecasts.csv.gz", forecast_columns)
    assert len(groups) == 288
    for row in rows(root, "stress_forecast_cells.csv"):
        key = tuple(row[c] for c in forecast_columns)
        losses = np.square(groups.pop(key))
        n, layout, method, q, h = key
        n, q, h = int(n), float(q), int(h)
        if method == "multinomial":
            var = 3. / n
        elif layout == "sorted":
            var = 0.
        elif method == "systematic":
            var = 4 * (float(layout)-0.5)**2
        else:
            var = 2. / n
        for _ in range(h):
            var = 0.9**2 * var + q*q / n
        observed, se = losses.mean(), losses.std(ddof=1)/np.sqrt(len(losses))
        assert abs(observed-var) <= max(5*se, 1e-12)
        assert row["passes"] == "1"
        np.testing.assert_allclose([var, observed, se], [float(row[k]) for k in ("analytic_C2","mse_C2","mcse_C2")], atol=1e-14)
    assert not groups

    groups = group_errors(root, "stress_updates.csv.gz", update_columns)
    assert len(groups) == 216
    oracles = {(str(r),str(y)): numerical_posterior(y,r) for r in (0.2,0.8) for y in (20.,22.,24.)}
    for row in rows(root, "stress_update_cells.csv"):
        key = tuple(row[c] for c in update_columns)
        losses = np.square(groups[key])
        np.testing.assert_allclose([oracles[key[-2:]], losses.mean(), losses.std(ddof=1)/np.sqrt(len(losses))],
            [float(row[k]) for k in ("reference_C", "mse_C2", "mcse_C2")], atol=1e-11, rtol=0)
    contrasts = list(rows(root, "stress_phase_contrasts.csv"))
    assert len(contrasts) == 12
    for row in contrasts:
        n, r, y = (row[k] for k in ("n", "r", "y"))
        delta = np.square(groups[n,"1.0","systematic",r,y])-np.square(groups[n,"0.5","systematic",r,y])
        se = delta.std(ddof=1) / np.sqrt(len(delta))
        np.testing.assert_allclose([delta.mean(), se, delta.mean()-1.96*se, delta.mean()+1.96*se],
            [float(row[k]) for k in ("delta_mse_C2","paired_mcse_C2","low95_C2","high95_C2")])


if __name__ == "__main__":
    check(Path(__file__).resolve().parent / "evidence")
    print("Verified every forecast calibration, six independent quadrature references and all phase contrasts.")
