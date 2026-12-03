#!/usr/bin/env python3
"""Run the offline reference table and distinct geometric/regression checks."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import bearing
from geodesy import Geodesic, angle, SPHERE_R, WGS_A, WGS_F

here = Path(__file__).resolve().parent


def verify_cli_boundary(folder):
    """Check the user-facing command as well as JSON/CSV missing-value semantics."""
    trials = [
        ("nanometre", ["45","0"], ["45",".00000000000005"], "1", 4, "unestimable", 0),
        ("through-start", ["10","0"], ["10.00001","0"], "2", 32, "fail", 1),
        ("coincident", ["10","0"], ["10","0"], "1", 32, "outside_selection", 0),
        ("double", ["10","0"], ["-10","179.99"], "1", 32, "outside_selection", 0),
    ]
    for name, start, end, radius, n, status, failed in trials:
        out=folder/name
        proc=subprocess.run([sys.executable,str(here/"bearing.py"),"point","--start",*start,
                             "--end",*end,"--radii",radius,"--directions",str(n),"--out",str(out)],
                            check=True,capture_output=True,text=True)
        result=json.loads((out/"result.json").read_text())
        with (out/"summary.csv").open() as f:
            cell=next(csv.DictReader(f))
        with (out/"directions.csv").open() as f:
            directions=list(csv.DictReader(f))
        assert cell["h1_status"]==status and result["h1_fail"]==failed, (name,cell)
        if status=="unestimable":
            assert result["h1_unestimable"]==1 and result["h1_tested"]==0
            assert result["h1_max_ratio"] is None and cell["h1_pass"]==""
            assert all(r["change_deg"] and not r["linear_deg"] for r in directions)
            assert "不可估 1" in proc.stdout and "低于报告精度" in proc.stdout
        if name=="through-start":
            passes=[r for r in directions if r["origin_transit"]=="True"]
            assert len(passes)==1 and abs(float(passes[0]["change_deg"]))==180
            assert passes[0]["relation"]=="same" and result["h2_witness"] is None
        if status=="outside_selection":
            assert all(not r["change_deg"] for r in directions)
        print(name, "CLI exit 0", status, cell["linear_status"])


def main():
    earth=Geodesic()
    maxima=dict(s_m=0.0,azi1_deg=0.0,azi2_deg=0.0,m12_m=0.0)
    with (here/"data/karney.csv").open() as f:
        for row in csv.DictReader(f):
            p,q = [(float(row["lat"+i]),float(row["lon"+i])) for i in ("1","2")]
            r=earth.inverse(p,q)
            diffs={}
            for field,value in zip(maxima,(r.s,r.a1,r.a2,r.m)):
                if row[field]:
                    err=value-float(row[field])
                    err=abs(angle(err) if field.endswith("deg") else err)
                    tol=(5e-4 if row["case"].startswith("solve") else
                         5e-8 if field.endswith("_m") else 2e-12)
                    assert err < tol,(row["case"],field,err,tol)
                    diffs[field]=err
                    if row["case"].startswith("table"):
                        maxima[field]=max(maxima[field],err)
            print(row["case"]," ".join(f"{k}={v:.4g}" for k,v in diffs.items()))
    # Analytic equatorial Jacobi solution on the ellipsoid.
    b=WGS_A*(1-WGS_F)
    equator=earth.inverse((0,0),(0,60))
    assert abs(equator.m-b*math.sin(WGS_A*math.pi/(3*b)))<5e-8
    transverse=bearing.records(earth,"equator",(0,0),(0,60),10,4)
    assert sorted(round(r["change_deg"],9) for r in transverse)==[-.000103867,0,0,.000103867]
    p,q=(10,0),(-10,179.99)
    path=earth.inverse(p,q)
    closure=[earth.inverse(earth.direct(p,az,path.s)[0],q).s for az in (path.a1,path.a2)]
    assert max(closure)<1e-6 and abs(angle(path.a1-path.a2))>150, closure
    assert earth.multiplicity(p,q,path)=="double"
    assert earth.multiplicity((90,0),(-90,15),earth.inverse((90,0),(-90,15)))=="continuum"
    print("Double solution endpoint closure (m)",closure)
    assert angle(179.99-(-179.99))<0 and abs(angle(179.99-(-179.99))+.02)<1e-12
    sphere=Geodesic(sphere=True)
    s=sphere.inverse((0,0),(0,90))
    assert abs(s.s-math.pi*SPHERE_R/2)<1e-7 and abs(s.m-SPHERE_R)<1e-7
    for label,lon,expected in (("inner",179.99,True),("edge",179.41,True),("outside",179,False)):
        center=bearing.offset(earth,(-10,lon),.25)
        rows=bearing.records(earth,label,p,center,1,32)
        flips=[r for r in rows if r["relation"]=="flip"]
        assert len(flips)==(13 if expected else 0),label
        assert all(abs(r["distance_change_m"])<1+2e-8 for r in rows)
        if label=="edge":
            assert max(abs(r["change_deg"]) for r in flips)<15
    bearing.WGS,bearing.SPHERE=earth,sphere
    with tempfile.TemporaryDirectory() as folder:
        out=Path(folder)
        result=bearing.run(SimpleNamespace(command="study",out=out,radii=[.1,1,10],directions=32))
        assert result["rows"]==960 and result["h1_eligible"]==7
        assert result["h1_pass"]==result["h1_eligible"] and result["h2_witness"]
        with (out/"directions.csv").open() as f:
            rows=list(csv.DictReader(f))
        violations=[r for r in rows if abs(float(r["distance_change_m"]))>float(r["radius_m"])+2e-8]
        assert not violations,"triangle inequality"
        ambiguous=[r for r in rows if r["case"]=="exact-cut"]
        assert len(ambiguous)==96 and all(not r["change_deg"] and r["alt_base_azi1_deg"] for r in ambiguous)
        errors=[float(r["sphere_error_deg"]) for r in rows if r["model"]=="sphere"]
        assert max(errors)<1e-11,errors
        verify_cli_boundary(out)
    print("All reference, metric, ambiguity, branch, wrap and sphere checks passed.")


if __name__=="__main__":
    main()
