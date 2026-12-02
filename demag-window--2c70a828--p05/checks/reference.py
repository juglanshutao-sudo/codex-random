"""Independent reference using the original directional data and singular values.
Run from the project root. No imports from the production implementation."""
import json
from pathlib import Path

import numpy as np

source = Path(__file__).resolve().parents[1] / "examples/eba24a_directions.txt"
step, magnitude, dec, inc = np.loadtxt(source).T
dec, inc = np.radians(dec), np.radians(inc)
vectors = magnitude[:, None] * np.array([
    np.cos(dec)*np.cos(inc), np.sin(dec)*np.cos(inc), np.sin(inc)
]).T
rows = []
for lo, hi in [(0, 90), (15, 90), (20, 80), (30, 80)]:
    selected = vectors[(step >= lo) & (step <= hi)]
    center = selected.mean(axis=0)
    _, singular, axes = np.linalg.svd(selected-center, full_matrices=False)
    axis = axes[0]
    if np.dot(selected[0]-selected[-1], axis) < 0:
        axis = -axis
    angles = np.degrees([
        np.arctan2(axis[1], axis[0]), np.arctan2(axis[2], np.hypot(*axis[:2])),
        np.arctan2(np.linalg.norm(singular[1:]), singular[0]),
        np.arctan2(np.linalg.norm(np.cross(axis, center)), np.dot(axis, center))
    ])
    rows.append(dict(zip(["first","last","n","dec","inc","MAD","DANG"],
                         [lo, hi, len(selected), angles[0]%360, *angles[1:]])))
print(json.dumps(rows, indent=2))
