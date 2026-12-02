"""Recalculate the analytic probability of covering the latent target and probe equivariance."""
import csv
import gzip
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import NormalDist,mean,stdev

def invoke(path,*args,status=0):
    cmd=[sys.executable,"-B","study.py","--out",str(path),*map(str,args)]
    res=subprocess.run(cmd,text=True,capture_output=True)
    assert res.returncode==status,res
    return res.stdout.strip() if status==0 else res.stderr.strip().splitlines()[-1]

def binrange(n,p,lo,hi):
    return sum(math.comb(n,r)*p**r*(1-p)**(n-r) for r in range(lo,hi+1))

def rank(n,q):
    return next(j for j in range(1,n+1) if binrange(n,j/n,(n+1)//2,n)>=q)

main=Path(sys.argv[1])
for name in ("summary.csv","config.json","trials.csv.gz"):
    assert (main/name).read_bytes()==(Path("evidence/main")/name).read_bytes()
print("All three default result files match the published bytes.")
with gzip.open(main/"trials.csv.gz","rt") as f:
    rows=[r for r in csv.DictReader(f) if r["n"]=="51" and r["method"]=="percentile"]
raw={r["trial_seed"]:int(r["covers_latent"]) for r in rows if float(r["width"])==0}
shift={r["trial_seed"]:int(r["covers_latent"]) for r in rows if float(r["width"])==2 and float(r["phase"])==.2}
deltas=[v-shift[k] for k,v in raw.items()]
rlo,rhi=rank(51,.025),rank(51,.975)
p=NormalDist().cdf(-.6)
print("Independent rank endpoints",rlo,rhi)
print("Exact model coverage raw",binrange(51,.5,rlo,rhi-1),"shifted",binrange(51,p,rlo,rhi-1))
print("Observed raw, shifted",sum(raw.values()),sum(shift.values()),"of",len(raw),"paired counts",dict(Counter(deltas)))
print("Paired difference, SE",mean(deltas),stdev(deltas)/math.sqrt(len(deltas)))
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    print("Invalid even n",invoke(tmp/"invalid","--sizes",8,status=2))
    assert not (tmp/"invalid").exists()
    outcomes=[]
    for idx,loc in enumerate(["0","1000000000000000000.1"]):
        path=tmp/f"loc{idx}"
        invoke(path,"--sizes",15,"--widths",0,"--phases",0,"--replicates",100,"--location",loc,"--scale",1)
        row=next(r for r in csv.DictReader((path/"summary.csv").open()) if r["method"]=="sign")
        with gzip.open(path/"trials.csv.gz","rt") as f:
            one=next(r for r in csv.DictReader(f) if r["method"]=="sign")
        print("Raw sign location",loc,"coverage",row["latent_coverage"],"collapse",row["collapse_rate"],
              "duplicates",row["mean_duplicate_fraction"],"example",[one[k] for k in ("lo","hi","latent_median","covers_latent")])
        outcomes.append(row)
    print("Translation equivariance",outcomes[0]["latent_coverage"]==outcomes[1]["latent_coverage"])
