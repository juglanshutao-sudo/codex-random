"""Analytic checks, a second oracle and preregistered counterexamples."""
import csv
import json
from pathlib import Path
from math import exp, log2

import numpy as np
from scipy.linalg import expm
from atlas import Network, simulate

load = lambda name: Network(json.loads((Path("examples") / f"{name}.json").read_text()))
pair = load("two-node")
assert abs(pair.positive_limit - 1) < 1e-14
assert abs(pair.spectral_limit - 1.6) < 1e-14
for t in (0., 0.1, 2., 50.):
    target = np.array([.2+.8*exp(-1.25*t), .2-.2*exp(-1.25*t)])
    np.testing.assert_allclose(pair.exact(t), target, atol=1e-14)

measure = {}
for method in ("forward", "backward"):
    errors = []
    for h in (.1, .05, .025, .0125):
        run = simulate(pair, h, 1., method)
        errors.append(run["end_wrms_K"])
    order = [log2(a/b) for a, b in zip(errors, errors[1:])]
    assert all(.88 < x < 1.12 for x in order), order
    measure[method] = dict(errors_K=errors, order=order)
one = []
result = simulate(pair, 3.2, 3.2, "backward", lambda i,t,v,m,r: one.append(v.copy()))
assert abs(np.diff(one[-1])[0] + .2) < 1e-14
assert result["peak_overshoot_K"] == 0
measure["z4"] = dict(measured_contrast=one[-1][0]-one[-1][1], analytic=exp(-4))

for name in ("two-node", "chain", "star", "islands"):
    net = load(name)
    for t in (.001, 1., 20.):
        reference = expm(-t * net.lap / net.c[:,None]) @ net.initial
        np.testing.assert_allclose(net.exact(t), reference, rtol=3e-12, atol=1e-13)
    rows = list(csv.DictReader((Path("evidence") / f"{name}.csv").open()))
    assert len(rows) == 16
    for row in rows:
        run = simulate(net, float(row["dt_s"]), float(row["requested_duration_s"]), row["method"])
        for key, value in run.items():
            if key.endswith("_ns"):
                continue
            if isinstance(value, str):
                assert value == row[key]
            else:
                np.testing.assert_allclose(value, float(row[key]), rtol=1e-7, atol=1e-10)
        if row["method"] == "backward":
            assert run["peak_overshoot_K"] < 1e-10
            assert run["peak_component_energy_drift_J"] < 1e-8
steady = Network(dict(capacity=[1,4], temperature=[300,300], edges=[[0,1,1]]))
assert simulate(steady,100,400,"forward")["peak_wrms_K"] == 0.
fraction = simulate(pair, .3, 1., "backward")
assert fraction["steps"] == 4 and fraction["factorizations"] == 2
isolated = Network(dict(capacity=[2], temperature=[300], edges=[]))
assert simulate(isolated, 4, 2, "forward")["peak_wrms_K"] == 0.
assert simulate(pair, 400, 200000, "forward")["status"] == "numeric_range_exceeded"
print(json.dumps(measure, indent=2))
