#!/usr/bin/env python3
"""Run the offline reference table and distinct geometric/regression checks."""
import csv
import math
import tempfile
from pathlib import Path
from types import SimpleNamespace
import bearing
from geodesy import Geodesic, angle, SPHERE_R

here = Path(__file__).resolve().parent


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
        assert result["rows"]==960 and result["h1_eligible"]>=6
        assert result["h1_pass"]==result["h1_eligible"] and result["h2_witness"]
        with (out/"directions.csv").open() as f:
            rows=list(csv.DictReader(f))
        violations=[r for r in rows if abs(float(r["distance_change_m"]))>float(r["radius_m"])+2e-8]
        assert not violations,"triangle inequality"
        ambiguous=[r for r in rows if r["case"]=="exact-cut"]
        assert len(ambiguous)==96 and all(not r["change_deg"] and r["alt_base_azi1_deg"] for r in ambiguous)
        errors=[float(r["sphere_error_deg"]) for r in rows if r["model"]=="sphere"]
        assert max(errors)<1e-11,errors
    print("All reference, metric, ambiguity, branch, wrap and sphere checks passed.")


if __name__=="__main__":
    main()
