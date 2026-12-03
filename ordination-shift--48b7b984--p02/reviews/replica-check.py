"""Independent audit. Run from any directory with a frozen source directory as argument."""
import csv
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import numpy as np

root=Path(sys.argv[1]).resolve()
rng=random.Random(48002)
worst=0.0
def close(a,b):
    global worst
    error = float(np.max(np.abs(np.asanyarray(a)-b)))
    worst=max(worst,error)
    assert error < 2e-9, error
def fits(x):
    gram=x@x.T
    dist2=gram.diagonal()[:,None]+gram.diagonal()[None,:]-2*gram
    return np.sqrt(np.maximum(dist2,0))
def stress(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(a) if np.any(a) else None
def cli(matrix,k,out):
    with out.open("w") as f:
        rows=csv.writer(f)
        labels=[f"L{i}" for i in range(len(matrix))]
        rows.writerow(["id",*labels])
        rows.writerows([[lab,*row] for lab,row in zip(labels,matrix)])
    cmd=[sys.executable,"-B",str(root/"ordination.py"),str(out),"-k",str(k)]
    return json.loads(subprocess.check_output(cmd))
def check(matrix,k,out):
    d=np.asarray(matrix,float)
    rec=cli(d,k,out)
    size=len(d)
    cent=np.eye(size)-np.ones((size,size))/size
    val=np.linalg.eigvalsh(-cent @ d**2 @ cent/2)[::-1]
    largest=max(abs(val))
    c=-val[-1] if val[-1] < -1e-10*largest else 0
    close(rec["raw_spectrum"],val)
    close(rec["c"],c)
    target=np.sqrt(d**2+(np.ones_like(d)-np.eye(size))*2*c)
    close(rec["target_distance"],target)
    for name,ref in (("positive",d),("lingoes",target)):
        m=rec[name]
        x=np.array(m["coordinates"])
        sig=np.array([1 if i%2 else -1 for i in range(x.shape[1])])
        for y in (x,x*sig):
            dist=fits(y)
            # Coincident projected points can lose half the precision upon Gram subtraction.
            dist[np.abs(np.array(m["map_distance"]))<1e-13]=0
            close(dist,m["map_distance"])
            close(dist,dist.T)
            if np.any(d):
                close(m["map_stress_raw"],stress(d,dist))
                close(m["map_stress_target"],stress(ref,dist))
        if name=="lingoes" and np.any(d):
            assert m["full_stress_target"]<1e-10
    return rec
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/"matrix.csv"
    tri=[[0,3,4],[3,0,5],[4,5,0]]
    r=check(tri,2,out)
    print("triangle correction",r["c"],"target stress",r["lingoes"]["full_stress_target"])
    r=check([[0 if i==j else min(abs(i-j),4-abs(i-j)) for j in range(4)] for i in range(4)],2,out)
    print("cycle",r["raw_spectrum"],r["lingoes_spectrum"],"map stresses",r["positive"]["map_stress_raw"],r["lingoes"]["map_stress_raw"])
    t=check(np.ones((4,4))-np.eye(4),2,out)
    print("simplex degenerate",t["positive"]["split_eigenspace"],t["lingoes"]["raw_neighbor_sets_preserved"])
    assert t["positive"]["split_eigenspace"] and t["lingoes"]["raw_neighbor_sets_preserved"] is None
    diffs=[]
    changes=[]
    for index in range(18):
        # Arbitrary dissimilarities include triangle inequality violations, an allowed input.
        upper=np.triu(np.array([[rng.randrange(1,110)/11 for _ in range(6)] for _ in range(6)]),1)
        d=upper+upper.T
        r=check(d,2,out)
        diff=r["lingoes"]["map_stress_raw"]-r["positive"]["map_stress_raw"]
        change=r["lingoes"]["raw_neighbor_sets_preserved"]-r["positive"]["raw_neighbor_sets_preserved"]
        diffs.append(diff)
        changes.append(change)
        if index <= 1:
            full=check(d,5,out)
            inv=np.array([3,1,4,2,0,5])
            s=check(3*d[np.ix_(inv,inv)],2,out)
            for key in ("positive","lingoes"):
                close(s[key]["map_stress_raw"],r[key]["map_stress_raw"])
                close(np.array(s[key]["map_distance"])/3,np.array(r[key]["map_distance"])[np.ix_(inv,inv)])
            print("novel",index,"2D delta",diff,change,"full Lingoes stress",full["lingoes"]["full_stress_target"])
    print("18 independent matrices, stressed relative to D, min/max changes",min(diffs),max(diffs),"neighbor count changes",min(changes),max(changes),"worst absolute oracle error",worst)
    target=Path(tmp)/"replay"
    proc=subprocess.run([sys.executable,"-B","experiment.py",str(target)],cwd=root,text=True,capture_output=True,check=True)
    print("author grid replay:",proc.stdout.strip())
    def records(p):
        with p.open() as f: return list(csv.DictReader(f))
    a,b=records(target/"grid.csv"),records(root/"data/grid.csv")
    assert len(a)==len(b)==640
    drifts=[]
    for row,ref in zip(a,b):
        for key,value in row.items():
            if value != ref[key]:
                delta=abs(float(value)-float(ref[key]))
                assert delta < 1e-10, (key,value,ref[key])
                drifts.append(delta)
    print("grid rows",len(a),"unequal serialized cells",len(drifts),"max cell error",max(drifts,default=0))
