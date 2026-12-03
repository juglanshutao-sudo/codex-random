"""Regression checks; writes replay files only into a temporary directory."""
import csv
import gzip
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from nyquist import METHODS, Loop, estimate, reference, reference_result, score
from run import process

ROOT = Path(__file__).resolve().parent


def case(n, d, k, method="adaptive", radius=150, budget=64):
    loop = Loop.build(n,d)
    r, path = estimate(loop,k,.003,radius,budget,method)
    return r, path, reference(loop,k)


def check_boundaries():
    count = 0
    for multiplicity in (1,2,3,4):
        for omega in (.125,1.,8.):
            d = np.polynomial.polynomial.polypow([omega**2,0.,1.],multiplicity)[::-1]
            loop = Loop.build([1],d)
            for method in METHODS:
                r,path = estimate(loop,1,.031,900,48,method)
                assert r["status"]=="open_axis_pole" and r["evaluations"]==0 and not path
                assert math.isclose(r["open_axis_omega"],omega,rel_tol=1e-9)
                assert r["p"] is None and r["z_est"] is None and r["z_raw"] is None
                assert reference(loop,0) is None
                count += 1
    # Repeated imaginary poles in mixed parity; resolved low-damping controls.
    for method in METHODS:
        mixed = np.polymul([1,2], np.polymul([1,0,4],[1,0,4]))
        r,_,_=case([1],mixed,0.1,method)
        assert r["status"]=="open_axis_pole" and math.isclose(r["open_axis_omega"],2.)
        for damping in (.03,.003,.00003):
            r,_,truth = case([1],[1,2*damping,1],.2,method)
            assert r["open_axis_omega"] is None and truth==0
        for k,omega in ((1,0.),(8,math.sqrt(3))):
            d=[1,-1] if k==1 else [1,3,3,1]
            r,_,truth=case([1],d,k,method)
            assert r["status"]=="critical_point" and r["z_est"] is None and truth is None
            assert r["z_raw"] is not None and math.isclose(r["boundary_omega"],omega)
    for k,want in ((7.999,0),(8.001,2)):
        r,_,truth=case([1],[1,3,3,1],k,"adaptive",radius=100)
        assert r["z_est"]==truth==want
        r,_,truth=case([1],[1,3,3,1],k,"fixed",radius=100)
        assert r["status"]=="budget_unresolved" and r["z_est"] is None and r["z_raw"] is not None
    print(f"PASS: {count} open-axis multiplicity × frequency × method cases, mixed parity, near-axis controls, DC/AC contact and accepted/raw boundaries.")


def check_reference():
    # Cover repeated real/complex roots on either side, and a singular Routh
    # table caused by symmetric poles away from the imaginary axis.
    for factor, per_factor in (([1,2],0),([1,-2],1),([1,2,2],0),
                                ([1,-2,2],2),([1,0,-4],1),([1,0,1],None)):
        for multiplicity in range(1,8//(len(factor)-1)+1):
            poly=np.polynomial.polynomial.polypow(factor[::-1],multiplicity)[::-1]
            loop=Loop.build([1],poly)
            expect=(None,"axis_boundary") if per_factor is None else (multiplicity*per_factor,"counted")
            assert reference_result(loop,0)==expect, (factor,multiplicity,expect)
    decision={"status":"stable","z_est":0}
    assert score(decision,None,"unknown")=="unscored"
    assert score(decision,None,"axis_boundary")=="wrong"
    with tempfile.TemporaryDirectory() as temp:
        cmd=[sys.executable,"-B",str(ROOT/"run.py"),str(ROOT/"examples/repeated-closed-loop.json"),
             "--out",temp,"--methods",*METHODS]
        subprocess.run(cmd,check=True,capture_output=True,text=True)
        with (Path(temp)/"summary.csv").open() as f:
            rows=list(csv.DictReader(f))
        assert [r["method"] for r in rows]==list(METHODS)
        assert all((r["status"],r["z_est"],r["reference_z"],r["reference_status"],r["outcome"],r["evaluations"])
                   ==("stable","0","0","counted","correct","48") for r in rows)
    print("PASS: public CLI scores (s+2)^2 correctly for four methods; signed repeated and symmetric roots through degree 8, genuine boundary vs unknown.")


def check_ablation():
    with gzip.open(ROOT/"evidence/v3/trials.csv.gz","rt") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==4608
    groups=Counter()
    for i in range(0,len(rows),4):
        quartet=rows[i:i+4]
        assert [r["method"] for r in quartet]==list(METHODS)
        for key in ("seed","block","omega","a","zeta","ratio","gain","budget","radius","omega_min","reference_z"):
            assert len({r[key] for r in quartet})==1
        for r in quartet:
            assert r["evaluations"]==r["budget"]
            assert bool(r["z_est"]) == (r["status"] in ("stable","unstable"))
            groups[r["seed"],"all",r["budget"],r["method"],r["outcome"]]+=1
            if float(r["zeta"])<=.01 and float(r["ratio"])>1:
                groups[r["seed"],"primary",r["budget"],r["method"],r["outcome"]]+=1
    with (ROOT/"evidence/v3/matrix.csv").open() as f:
        matrix=list(csv.DictReader(f))
    assert len(matrix)==48
    for r in matrix:
        for outcome in ("correct","wrong","undecided"):
            key=(r["seed"],r["group"],r["budget"],r["method"],outcome)
            assert int(r[outcome])==groups[key]
    assert groups["27411","primary","48","anchored_static","correct"] == 19
    print("PASS: 1,152 equal-cost quartets, 4,608 raw outcomes, 48 exact matrix aggregates; seeded static reproduces independent 19/64.")


def main():
    check_reference()
    check_boundaries()
    check_ablation()
    for method in ("fixed","adaptive"):
        for k,z,w,p,label in [(0,1,0,1,"unstable"),(2,0,1,1,"stable")]:
            r,path,t = case([1],[1,-1],k,method)
            assert (r["z_est"],r["w"],r["p"],r["status"],t)==(z,w,p,label,t) and t==z
            assert len(path)==2*r["budget"]-1 and path[0][1:3]==path[-1][1:3]
            assert sum(not row[-1] for row in path)==r["evaluations"]==r["budget"]
        for num,den,k,omega in [([1],[1,-1],1,0),([1],[1,3,3,1],8,math.sqrt(3)),
                                 ([1],[1,0,1,1],-1,0)]:
            r,_,t=case(num,den,k,method)
            assert r["status"]=="critical_point" and math.isclose(r["boundary_omega"],omega,abs_tol=1e-12) and t is None
        assert case([1],[1,0,1],0.3,method)[0]["status"]=="open_axis_pole"
        assert case([1],[1,8],0.3,method,radius=1)[0]["status"]=="radius_unverified"
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        for name in ("lesson","adaptive-miss","boundary"):
            spec=json.loads((ROOT/"examples"/f"{name}.json").read_text())
            actual = process(spec,directory)
            for row in actual:
                with (directory/row["contour"]).open() as f:
                    points=list(csv.DictReader(f))
                assert len(points)==2*row["evaluations"]-1
                assert math.isclose(float(points[-1]["accumulated_turns"]), row["turns_raw"],abs_tol=1e-9)
            if name=="lesson":
                assert [r["outcome"] for r in actual]==["correct","correct","wrong","correct"]
            if name=="adaptive-miss":
                assert all(r["outcome"]=="wrong" for r in actual)
    with (ROOT/"evidence/v1/trials.csv").open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==1152
    counts=Counter()
    for i in range(0,len(rows),2):
        a,b=rows[i:i+2]
        assert a["method"]=="fixed" and b["method"]=="adaptive"
        for key in ("block","omega","a","zeta","ratio","gain","budget","evaluations","radius","omega_min","reference_z"):
            assert a[key]==b[key]
        assert a["evaluations"]==a["budget"]
        counts[a["budget"],a["method"],a["outcome"]]+=1
        counts[b["budget"],b["method"],b["outcome"]]+=1
    assert counts["24","adaptive","undecided"]>0
    assert sum(counts.values())==1152
    print("PASS: sign for unstable open poles, closure and physical evaluations, DC and unsampled axis crossings, boundary guards, paired costs, 3 replay fixtures, 1152 study rows.")

if __name__=="__main__":
    main()
