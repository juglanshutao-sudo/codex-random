"""Feasibility: independent linearized radial errors vs 3-column information model."""
import json
import numpy as np

rng = np.random.default_rng(901)
results = []
for name, angles in (
    ("uniform", np.linspace(-25, 25, 24)),
    ("three", np.repeat([-25., 0., 25.], [6, 12, 6])),
):
    radians = np.deg2rad(angles)
    jac = np.column_stack([np.cos(radians), np.sin(radians), np.ones(24)])
    error = rng.normal(size=(24, 5000))
    estimates = np.linalg.lstsq(jac, error, rcond=None)[0][2]
    expected = np.sqrt(np.linalg.inv(jac.T @ jac)[2, 2])
    observed = np.std(estimates, ddof=1)
    assert abs(observed / expected - 1) < .05
    results.append(dict(plan=name, touches=int(len(angles)), predicted_sd=float(expected),
                        simulated_sd=float(observed)))
print(json.dumps(results, indent=2))
