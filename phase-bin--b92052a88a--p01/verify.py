"""Reproduce stored experiments and compare bins with independent quadrature."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from model import analyze

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def run(args, expected=0):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, timeout=60)
    if p.returncode != expected:
        raise RuntimeError(f"{args}: expected {expected}, got {p.returncode}; {p.stderr}")
    return p.stdout


def close(actual, target, tol=4e-11):
    if not math.isclose(actual, target, abs_tol=tol, rel_tol=tol):
        raise AssertionError(f"{actual:.16g} differs from {target:.16g}")


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def compare_tables(left, right):
    a, b = rows(left), rows(right)
    assert len(a) == len(b)
    for x, y in zip(a, b):
        assert x.keys() == y.keys()
        for k in x:
            try:
                v, w = float(x[k]), float(y[k])
            except ValueError:
                assert x[k] == y[k]
            else:
                close(v, w)


def integrate_cell(cell, shape, width):
    # Composite midpoint integration uses only the density. It does not call
    # CDF differences, truncated normal moments or the analytic estimator.
    left, right, q = (cell[k] for k in ("left","right","q"))
    if shape=="uniform":
        a, b = -math.sqrt(3), math.sqrt(3)
        left, right = max(left, a), min(right, b)
        def density(x):
            return 1/(b-a)
    else:
        sd = width if shape=="mixture" else 1
        offset = math.sqrt(1-sd**2)
        def density(x):
            return sum(math.exp(-0.5*((x-c)/sd)**2) for c in [-offset, offset]) / (2*math.sqrt(2*math.pi)*sd)
    n = 6000
    dx = (right-left)/n
    mass, x1, e1, e2, xe = [], [], [], [], []
    for i in range(n):
        x = left+(i+0.5)*dx
        p, e = density(x)*dx, q-x
        mass.append(p)
        x1.append(x*p)
        e1.append(e*p)
        e2.append(e*e*p)
        xe.append(e*x*p)
    return list(map(math.fsum, (mass,x1,e1,e2,xe)))


def main():
    v0 = json.loads(run(["research/probe.py"]))
    assert v0 == json.loads((ROOT/"evidence/v0-probe.json").read_text())
    assert v0[1]["raw_bias"] == "-1/12" and v0[1]["corrected_bias"] == "-1/6"
    v2 = json.loads(run(["research/challenges.py","v2"]))
    assert v2["relative_error"] < 1e-8 and v2["v1_origin_subtraction"] == 0.0
    v3 = json.loads(run(["research/challenges.py","v3"]))
    assert len(v3["analytic_phases"]) == 4 and v3["integer_grid_roots_tested"] == 160
    checked = 0
    for sh,h,phase,width in [("gaussian",0.63,0.33,1),("uniform",0.91,0.17,1),
                              ("mixture",0.77,0.35,0.12)]:
        res, cells = analyze(sh,h,phase,width)
        for c in cells:
            obs = integrate_cell(c,sh,width)
            for key, value in zip(["mass","x1","error1","error2","x_error"], obs):
                close(c[key], value, 3e-8)
            checked += 1
        close(res["mass"], 1)
        close(res["balance_residual"], 0)
        mirror = analyze(sh,h,1-phase,width)[0]
        close(mirror["rounded_variance"],res["rounded_variance"])
    h = math.sqrt(3)/2
    aligned = analyze("uniform",h,0.5)[0]
    close(aligned["raw_bias"],-h*h/12)
    close(aligned["corrected_bias"],-h*h/6)
    assert analyze("uniform",h,0)[0]["winner"] == "corrected"
    assert analyze("uniform",4,0)[0]["corrected_negative"]
    for i in range(32):
        assert analyze("gaussian",0.5,i/32)[0]["winner"] == "corrected"
    assert {analyze("mixture",1,i/32,0.12)[0]["winner"] for i in range(32)} == {"corrected","raw"}
    for sh in ("gaussian", "uniform", "mixture"):
        a,b = [analyze(sh,2,p)[0] for p in (0,1)]
        assert a == b
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        output = tmp/"replay"
        run(["phasebin.py","sweep","examples/study.json","--out",str(output)])
        for f in ("sweep.csv","crossings.csv","uniform-regions.csv","uniform-boundaries.csv"):
            compare_tables(output/f,ROOT/"evidence/study"/f)
        hidden = tmp/"hidden"
        run(["phasebin.py","sweep","examples/hidden-window.json","--out",str(hidden)])
        for f in ("sweep.csv","crossings.csv","uniform-regions.csv","uniform-boundaries.csv"):
            compare_tables(hidden/f, ROOT/"evidence/v3-hidden-window"/f)
        info=json.loads((hidden/"summary.json").read_text())
        assert info["crossing_events"] == 0 and info["uniform_boundary_count"] == 4
        assert "Sampled" in info["crossing_scope"]["gaussian_and_mixture"]
        one = tmp/"rare"
        run(["phasebin.py","case","--shape","mixture","--width",".075","--step","5","--phase",".17","--out",str(one)])
        current = json.loads((one/"summary.json").read_text())["rounded_variance"]
        assert math.isclose(current, v2["independent_two_bin_value"], rel_tol=1e-8, abs_tol=0)
        compare_tables(one/"cells.csv",ROOT/"evidence/v2-rare-cell/cells.csv")
        run(["phasebin.py","case","--shape","uniform","--step",str(h),"--phase","0.5","--out",str(tmp/"case")])
        compare_tables(tmp/"case/cells.csv",ROOT/"evidence/aligned/cells.csv")
        for bad in ("nan","0","1000"):
            run(["phasebin.py","case","--shape","uniform","--step",bad,"--out",str(tmp/"bad")],2)
        assert not (tmp/"bad").exists()
        run(["phasebin.py","sweep","examples/study.json","--out",str(output)],2)
    print(f"PASS — exact V0 controls, {checked} bins x 5 quadrature moments, H1–H3, mirror/period invariance, 594-row replay, rare-bin relative accuracy, 4 hidden roots, 640 analytic biases, 160 analytic roots, CLI errors and replay")


if __name__ == "__main__":
    main()
