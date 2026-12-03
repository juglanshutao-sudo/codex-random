"""Regression evidence for scale invariance and per-axis resolution."""
import json
import math

import numpy as np

from experiment import analyze

scaled = []
for top in (3, 4):
    for scale in (1., 1e-160, 1e-180, 1e-200, 1e-220, 1e-300):
        case = {"spectrum": [scale, 2*scale, top*scale],
                "rotation": {"plane": "23", "degrees": 30}}
        r = analyze(case)["metrics"]
        assert abs(r["projector_norm"] - .5) < 1e-12
        assert abs(r["sin_bound"] - .5) < 1e-12
        assert math.isclose(r["base_residual_fro"], .5*(top-2)*scale, rel_tol=1e-12)
        scaled.append(dict(scale=scale, top=top, **{k:r[k] for k in (
            "base_residual_fro", "separation", "projector_norm", "sin_bound")}))
m = analyze({"spectrum":[0,2,2], "E":np.zeros((3,3)).tolist()})["metrics"]
assert m["axis1_deg"] == 0 and m["axis2_deg"] is None and m["plane_deg"] is None

rng = np.random.default_rng(503174)
count = 0
largest_error = 0.
for _ in range(500):
    spectrum = np.sort(rng.normal(size=3))
    g = rng.normal(size=(3,3))
    e = .08*(g+g.T)
    normal = np.linalg.eigh(np.diag(spectrum)+e)[1][:, -1]
    expected = np.linalg.norm(normal[:2])
    r = analyze({"spectrum":spectrum.tolist(),"E":e.tolist()})["metrics"]
    largest_error = max(largest_error, abs(r["projector_norm"]-expected))
    if r["sin_bound"] is not None:
        assert expected <= r["sin_bound"] + 1e-12
        count += 1
assert count == 487
print(json.dumps({"scales": scaled, "upper_double_root": m,
                  "general_trials": 500, "defined_original_bounds": count,
                  "max_normal_error": largest_error}, indent=2))
