"""Audit continuous roots, the discontinuous boundary, and scan censoring."""
import json
import math

import numpy as np

from experiment import boundaries, records
from eiglab import coupling, metrics
from refine import crossing

grid = list(records())
report = {}
for threshold in (.01, 5., 89.):
    rows = boundaries(grid,threshold)
    counts = {}
    largest_error = 0.
    for r in rows:
        kind = r["kind"]
        counts[kind] = counts.get(kind,0) + 1
        crit = r["critical_ratio"]
        if crit is None:
            continue
        assert r["first_above_ratio"] <= crit <= r["previous_ratio"]
        delta,phi = r["inner_over_eta"],r["phi_deg"]
        def dense(gap):
            a = np.diag([0.,delta,delta+gap])
            return metrics(a, a+coupling(1.,phi))
        fit = dense(crit)
        if kind == "degenerate-jump":
            assert fit["plane_deg"] is None
            assert abs(dense(crit*.99999)["plane_deg"]-90.) < 1e-9
            assert dense(crit*1.00001)["plane_deg"] < 1e-9
        else:
            largest_error=max(largest_error,abs(fit["plane_deg"]-threshold))
            assert abs(fit["plane_deg"]-threshold)<2e-9
    report[str(threshold)] = {"statuses":counts, "max_dense_error_degrees":largest_error}
assert "above-at-start" in report["0.01"]["statuses"]
assert "no-exceedance" in report["89.0"]["statuses"]
assert crossing(.1,15,5,None,None,True)["kind"] == "unresolved"
print(json.dumps(report, indent=2))
