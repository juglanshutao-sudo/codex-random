"""Counterexamples and cross-checks for the two residual/separation pairs."""
import json
from pathlib import Path

import numpy as np

from experiment import analyze

scenarios = {name:json.loads((Path(__file__).parent/"examples"/(name+".json")).read_text())
             for name in ("mixed","boundary")}
scenarios["rotation_bound_reversal"] = {"spectrum":[1.,2.,4.],"rotation":{"plane":"23","degrees":30}}
scenarios["common_shift"] = {"spectrum":[0,1,10],"E":(5*np.eye(3)).tolist()}
scenarios["unresolved_plane"] = {"spectrum":[0,2,2],"E":np.zeros((3,3)).tolist()}
scenarios["cross_spectrum_lost"] = {"spectrum":[0,1,10],"E":(10*np.eye(3)).tolist()}
report = {}
for name,case in scenarios.items():
    m = analyze(case)["metrics"]
    report[name] = {key:m[key] for key in (
        "axis1_deg","plane_deg","projector_norm","base_residual_fro","separation",
        "sin_bound","ritz_residual_fro","ritz_separation","ritz_sin_bound","weyl_isolated")}
assert report["rotation_bound_reversal"]["ritz_sin_bound"] > report["rotation_bound_reversal"]["sin_bound"]
assert report["common_shift"]["sin_bound"] > 1 and report["common_shift"]["ritz_sin_bound"] == 0
assert report["cross_spectrum_lost"]["sin_bound"] is None
assert report["cross_spectrum_lost"]["ritz_sin_bound"] == 0
assert report["boundary"]["plane_deg"] == 90 and report["boundary"]["ritz_sin_bound"] is None
rng = np.random.default_rng(503174)
counts = {"sin_bound":0, "ritz_sin_bound":0}
both = tighter = 0
worst_excess = 0.
for _ in range(500):
    spectrum = np.sort(rng.normal(size=3))
    g = rng.normal(size=(3,3))
    e = .08*(g+g.T)
    q = np.linalg.eigh(np.diag(spectrum)+e)[1][:,-1]
    expected = np.linalg.norm(q[:2])
    m = analyze({"spectrum":spectrum.tolist(),"E":e.tolist()})["metrics"]
    for key in counts:
        if m[key] is not None:
            worst_excess = max(worst_excess, expected - m[key])
            assert expected <= m[key]+1e-12
            counts[key] += 1
    if all(m[key] is not None for key in counts):
        both += 1
        tighter += int(m["ritz_sin_bound"] < m["sin_bound"])
report["random"] = dict(seed=503174,trials=500,valid=counts,
                        both=both,ritz_strictly_tighter=tighter,max_observed_excess=worst_excess)
print(json.dumps(report,indent=2))
