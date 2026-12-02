"""Compare the cell variance formula against independent draws, test invariance."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import estimate, integral, strata
from population import mse_at

rng = np.random.default_rng(92841)
for n, nx, ny, angle in [(16, 8, 2, 0.0), (64, 8, 8, 0.27), (16, 2, 8, 0.75)]:
    f = 1.37
    h = [(1, 0.34), (3, 0.16)]
    exact = mse_at(angle, f, h, nx, ny, n)
    assert abs(exact - mse_at(np.pi/2-angle, f, h, ny, nx, n)) < 1e-15
    errors = []
    for batch in range(30):
        trials = 512
        dirs = np.full(trials, angle)
        phases = rng.uniform(-np.pi, np.pi, (trials, 2))
        mean = estimate(strata(rng, trials, nx, ny), f, dirs, phases, h)
        errors.extend((mean - integral(f, dirs, phases, h))**2)
    residual = (np.mean(errors) - exact) / (np.std(errors, ddof=1) / np.sqrt(len(errors)))
    print(f"{nx}x{ny}: {len(errors)} independent trials; population={exact:.8g}; simulation={np.mean(errors):.8g}; z={residual:.3f}")
    assert abs(residual) < 4.5
assert mse_at(0.5, 0, [(1, 0.5)], 8, 2, 16) == 0
assert mse_at(0.5, 1e-9, [(1, 0.5)], 8, 2, 16) > 0
print("constant texture, tiny positive frequency, and axis swaps checked")
