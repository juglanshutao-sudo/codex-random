"""Compare a numerical box integral with the analytic filter and check cell coverage."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import estimate, integral, strata

harmonics = [(1, 0.34), (3, 0.16)]
axis = (np.arange(512) + 0.5) / 512 - 0.5
points = np.stack(np.meshgrid(axis, axis), axis=-1).reshape(1, -1, 2)
phase = np.array([[0.48, -1.2]])
errors = []
for f, angle in [(0, 0.9), (1, 0), (0.93, 0.22), (2.57, -0.83)]:
    theta = np.array([angle])
    truth = integral(f, theta, phase, harmonics)
    numeric = estimate(points, f, theta, phase, harmonics)
    error = float(abs(truth[0] - numeric[0]))
    print(f"f={f:.2f} angle={angle:+.2f} exact={truth[0]:.9f} midpoint={numeric[0]:.9f} error={error:.3g}")
    errors.append(error)
assert max(errors) < 1e-5
samples = strata(np.random.default_rng(1), 50, 8, 2) + 0.5
for trial in samples:
    assert len(np.unique((trial * [8, 2]).astype(int), axis=0)) == 16
print("50/50 rectangles occupy all 8 × 2 cells")
