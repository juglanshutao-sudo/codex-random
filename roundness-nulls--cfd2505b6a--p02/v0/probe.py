"""V0 feasibility experiment. Run independently of the V1 code."""
import json
from pathlib import Path

import numpy as np

angles = np.deg2rad([0, 120, 240])
projection = np.column_stack([np.cos(angles), np.sin(angles)])
w = np.ones(3) / np.sqrt(3)
theta = 2 * np.pi * np.arange(360) / 360
shape_readings = np.cos(2 * (theta[:, None] + angles))
motion, *_ = np.linalg.lstsq(projection, shape_readings.T, rcond=None)
same_readings = (projection @ motion).T
out = {
    "angles_deg": [0,120,240],
    "gain_by_order": {str(k): float(abs(w @ np.exp(1j*k*angles))) for k in range(1,7)},
    "translation_projection_residual": float(abs(w @ projection).max()),
    "two_worlds_max_sensor_difference_um": float(abs(shape_readings-same_readings).max()),
    "shape_peak_amplitude_um_in_world_A": 1.0,
    "shape_peak_amplitude_um_in_world_B": 0.0,
    "unresolved": "Does maximin placement generalize to noisy, misaligned held-out profiles?"
}
assert out["two_worlds_max_sensor_difference_um"] < 1e-12
assert np.isclose(out["gain_by_order"]["3"], np.sqrt(3))
Path(__file__).with_name("result.json").write_text(json.dumps(out, indent=2)+"\n")
print(json.dumps(out, indent=2))
