"""Regression checks; writes replay files only into a temporary directory."""
import csv
import json
import math
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from nyquist import Loop, estimate, reference, score
from run import process

ROOT = Path(__file__).resolve().parent


def case(n, d, k, method="adaptive", radius=150, budget=64):
    loop = Loop.build(n,d)
    r, path = estimate(loop,k,.003,radius,budget,method)
    return r, path, reference(loop,k)


def main():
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
