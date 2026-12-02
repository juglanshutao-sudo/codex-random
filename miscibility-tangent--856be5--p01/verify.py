"""Independent checks. Uses exhaustive two-node choices on both grid parities."""
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np
from thermo import Hull, boundaries


def direct(x, chi):
    if x in (0, 1):
        return 0.
    return x * math.log(x) + (1-x)*math.log1p(-x) + chi*x*(1-x)


def enumerate_pairs(x, chi, nodes):
    points = np.linspace(0., 1., nodes)
    best = direct(x, chi)
    for i, a in enumerate(points):
        for b in points[i+1:]:
            if a <= x <= b:
                u = (x-a)/(b-a)
                best = min(best, (1-u)*direct(a,chi)+u*direct(b,chi))
    return best


def main():
    gains, masses, fractions, errors = [], [], [], []
    query_count = 0
    for chi in (-30., 0., 1.8, 2., 2.0001, 2.01, 2.5, 3.5, 30.):
        for nodes in (9, 10, 31):
            h = Hull(chi, nodes)
            compositions = list(np.linspace(0,1,37)) + [.11135,.5003]
            if h.ref:
                for a in (h.ref.binodal, h.ref.spinodal):
                    compositions.extend([a,1-a])
                assert h.bulk(h.ref.binodal)["continuous"]["phases"] == 1
                assert h.bulk(h.ref.spinodal)["homogeneous_state"] == "spinodal"
                b = h.ref.binodal
                assert 0 < b < h.ref.spinodal < .5
                assert abs(math.log(b/(1-b))+chi*(1-2*b)) < 1e-10
            else:
                assert h.gap is None
            for x in compositions:
                result = h.bulk(x)
                grid, ref = result["grid"], result["continuous"]
                errors.append(abs(grid["f_equilibrium"]-enumerate_pairs(x,chi,nodes)))
                assert ref["f_equilibrium"] <= grid["f_equilibrium"] + 1e-12
                for s in (grid,ref):
                    fractions.append(abs(s["fraction_left"]+s["fraction_right"]-1))
                    masses.append(s["mass_residual"])
                    gains.append(s["gain"])
                query_count += 1
    assert max(errors) < 1e-12 and max(masses) < 1e-12 and max(fractions) < 1e-12
    assert min(gains) >= -1e-12
    assert Hull(2.0001,51).gap is None and Hull(2.01,9).gap is None
    assert Hull(2.0001,201).gap and Hull(2.01,51).gap
    assert boundaries(np.nextafter(2.,3.)).binodal < .5
    for bad in (["--bulk","-0.1"],["--chi","nan"],["--nodes","2"],["--chi","31"]):
        cmd = [sys.executable, str(Path(__file__).with_name("phase.py")),"query","--chi","2.5","--bulk",".2",*bad]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        assert proc.returncode == 2 and "error:" in proc.stderr
    h1 = [Hull(c,51).summary()["missed_width"] for c in [2.1,2.5,3.5]]
    worst = {n:max(Hull(c,n).summary()["endpoint_error"] for c in [2.01,2.1,2.5,3.5]) for n in [51,201,801]}
    assert min(h1) > 0 and worst[801] < worst[51]
    print(json.dumps(dict(queries=query_count, exhaustive_max_error=max(errors),
               max_mass_residual=max(masses), max_phase_sum_error=max(fractions),
               min_accepted_gain=min(gains),invalid_cli_cases=4,
               positive_missed_width=h1,worst_endpoint_error=worst),indent=2))


if __name__ == "__main__":
    main()
