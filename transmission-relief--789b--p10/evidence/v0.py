"""Probe inverse stability and the actual loss from leaving out a measured step."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calibration import Calibration

cal = Calibration(ROOT / "examples/orsl_550nm.csv")
target = np.linspace(cal.trans[-1], cal.trans[0], 256)
roundtrip = np.max(np.abs(cal.forward(cal.thickness(target)) - target))
assert roundtrip < 1e-12
print(json.dumps({"measured":cal.description(), "max_math_roundtrip_abs_T":float(roundtrip),
                  "interior_steps_predicted_from_neighbors":cal.leave_one_out()},
                 indent=2))
