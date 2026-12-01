"""Check the shipped 2-D calibration trial, raw phase estimates and failure controls."""
import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from calibration import recover


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidence/calibration")
s = json.loads(Path("examples/calibration.json").read_text())
cfg = json.loads(Path("examples/classroom.json").read_text())
actual = np.array(cfg["arrays"]["board"]) + s["offsets_m"]
expected = actual - actual[0]
pilots = np.load(out / "pilots-clean.npy", allow_pickle=False)
assert pilots.shape == (2,5,800)
# For orthogonal pilot headings the projected coordinates can be read directly.
# Use a complex sinusoidal dot product instead of the calibration implementation's FFT.
f, fs, c = 420, 8000, 343
phase_reference = np.exp(-2j*np.pi*f*np.arange(pilots.shape[-1])/fs)
coef = pilots @ phase_reference
xy = np.angle(coef / coef[:, :1]).T * c / (2*np.pi*f)
np.testing.assert_allclose(xy, expected, atol=1e-12)
layout_rows = read_rows(out / "layouts.csv")
assert len(layout_rows) == (1+3*s["repeats"])*5
first = np.array([[float(r["x_m"]),float(r["y_m"])] for r in layout_rows if r["snr"]=="clean"])
np.testing.assert_allclose(first, xy, atol=1e-12)
targets = np.load(out / "heldout-pressure.npy", allow_pickle=False)
assert targets.shape == (8,5,800)
bearings = read_rows(out / "bearings.csv")
summary = read_rows(out / "summary.csv")
assert len(bearings)==392 and len(summary)==4
for r in summary:
    errors = [float(x["fit_error_deg"]) for x in bearings if x["snr"] == r["pilot"]]
    np.testing.assert_allclose(np.mean(errors), float(r["mean_fit_error_deg"]))
    assert all(float(x["known_error_deg"]) == 0 for x in bearings)
    print(f"{r['pilot']}: {len(errors)} held-out bearings, mean absolute error {np.mean(errors):.3f}°")
quality = [float(r["mean_fit_error_deg"]) for r in summary]
assert 0 == quality[0] < quality[1] < quality[2] < quality[3]
assert quality[1] < 5.5 < quality[3]
for headings, bound in [([12,192], .1), ([0,90], .45)]:
    try:
        recover(pilots, headings, f, fs, c, bound)
    except ValueError as exc:
        print("Rejected control:", exc)
    else:
        raise AssertionError("unidentifiable calibration accepted")
image = Image.open(out / "calibration.png")
image.load()
print("Orthogonal pilot phase and fitted coordinates agree; decoded figure:", image.size)
