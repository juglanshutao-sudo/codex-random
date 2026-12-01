"""Post-review regressions. Source-independent solutions use reduced equations."""
import json
from math import exp
from pathlib import Path

import numpy as np
from atlas import Network, simulate, step_budget


def final(net, h, t, method="backward"):
    values = []
    result = simulate(net, h, t, method, lambda i, t, v, m, r: values.append(v.copy()))
    assert result["status"] == "finite"
    return values[-1], result


square = Network(json.loads(Path("examples/stiff-square.json").read_text()))
target = [.5 + .5*exp(-1)]*2 + [.5 - .5*exp(-1)]*2
np.testing.assert_allclose(square.exact(.5), target, atol=2e-14, rtol=0)
temps, backward = final(square, .5, .5)
np.testing.assert_allclose(temps, [.75,.75,.25,.25], atol=2e-14, rtol=0)
_, forward = final(square, .5, .5, "forward")
assert abs(forward["end_wrms_K"] - .5*exp(-1)) < 2e-14
record = dict(square=dict(reference=square.exact(.5).tolist(),
                          backward=temps.tolist(), forward_wrms_K=forward["end_wrms_K"]))
for strength in (1e-12, 1e-16):
    weak = Network(dict(capacity=[1]*3, temperature=[1,1,0],
                        edges=[[0,1,1],[1,2,strength]]))
    np.testing.assert_allclose(weak.exact(0), [1,1,0], atol=1e-14)
    # Equal-capacity path: roots have sum 2(1+e) and product 3e.
    fast = 1 + strength + (1-strength+strength**2)**.5
    slow = 3*strength/fast
    # Third node starts at 0, derivative e, equilibrium 2/3.
    a = (strength - fast*(2/3))/(fast-slow)
    expected = 2/3 + a*exp(-slow/strength)
    np.testing.assert_allclose(weak.exact(1/strength)[2], expected, atol=2e-14, rtol=0)
    record[f"bridge_{strength:g}"] = dict(T2_K=weak.exact(1/strength)[2], scalar=expected)
strong = Network(dict(capacity=[1]*3, temperature=[0,0,1], edges=[[0,1,1e16],[1,2,1]]))
values, result = final(strong, .1, 1)
# At this contrast the strong pair is isothermal to float64 precision.
expected_be = 1/3 + 2/3 * 1.15**-10
expected_exact = 1/3 + 2/3 * exp(-1.5)
assert abs(values[2] - expected_be) < 2e-14
assert abs(strong.exact(1)[2] - expected_exact) < 2e-14
assert result["peak_component_energy_drift_J"] < 2e-14
record["stiff_path"] = dict(T2_K=values[2], reference_K=strong.exact(1)[2],
                            drift_J=result["peak_component_energy_drift_J"])
bounds = []
for name in ("two-node", "chain", "star", "islands"):
    net = Network(json.loads(Path(f"examples/{name}.json").read_text()))
    equilibrium = np.zeros_like(net.initial)
    for ids in net.components:
        equilibrium[ids] = np.average(net.initial[ids], weights=net.c[ids])
    norm = np.average((net.initial - equilibrium)**2, weights=net.c)**.5
    for tol in (.01, .1, .6):
        budget = step_budget(net, tol)
        for method in ("forward", "backward"):
            h = budget[method+"_step_s"]
            _, out = final(net, h, 11.375*h, method)
            observed = out["peak_wrms_K"]/norm
            assert observed <= tol + 1e-12
            bounds.append(dict(case=name, tolerance=tol, method=method, observed=observed))
record["budget_checks"] = bounds
print(json.dumps(record, indent=2))
