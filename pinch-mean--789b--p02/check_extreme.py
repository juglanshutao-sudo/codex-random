import math
from exchanger import Case, case_run
from readout import bounds

for flow in ("parallel", "counter"):
    for ch, cc in ((1e9, .001), (.001, 1e9)):
        r, _ = case_run(Case(flow, 100., 20., ch, cc, ((1., .000001),)), 128)
        for column in ("Q_fv_W", "Q_hot_W", "Q_cold_W"):
            assert math.isclose(r[column], r["Q_ntu_W"], rel_tol=1e-10), (flow, ch, column, r)
        print(flow, ch, cc, r["Q_hot_W"], r["Q_cold_W"])
assert bounds(20., 10., 20., 10., 1., 2.) == (18., 22., False)
lo, hi, flag = bounds(100., 20., 60., 60., .1, 700.)
assert flag and lo == 0 and hi > 0
print("A displayed zero pinch permits duty from", lo, "to", hi, "W under the stated resolution.")
