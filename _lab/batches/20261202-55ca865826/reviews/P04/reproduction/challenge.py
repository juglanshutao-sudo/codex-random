"""Run against an extracted P04 directory. Output evaluation JSON on stdout."""
import csv
import gzip
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist
import subprocess
import sys
from tempfile import TemporaryDirectory

import mpmath as mp
import numpy as np

root = Path(sys.argv[1]).resolve()
cfg = json.loads((root/"demo/service.json").read_text())
cp = subprocess.run([sys.executable,"wedge.py","inspect","demo/service.json","--mask","A shutdown"],
                    cwd=root,capture_output=True,text=True,check=True)
inspection=json.loads(cp.stdout)
w=np.array([e["weight"] for e in inspection["cell_weights"]])
cells=[(e["cluster"],e["period"]) for e in inspection["cell_weights"]]
se=inspection["se"];z=NormalDist().inv_cdf(.975)
noise = []
with gzip.open(root/"evidence/v1/draws.csv.gz","rt") as stream:
    for row in csv.DictReader(stream):
        noise.append([float(row[f"error.{k}.p{p}"]) for k,p in cells])
epsilon=np.array(noise)@w
trends=[]
for k in cfg["clusters"]:
    b=float(np.array([.24*(p-1)*(c==k) for c,p in cells])@w)
    expected=NormalDist().cdf(z-b/se)-NormalDist().cdf(-z-b/se)
    trends.append(dict(cluster=k,drift_per_period=.24,bias=b,se=se,analytic_coverage=expected,
                       observed_hits=int((abs(epsilon+b)<=z*se).sum()),repetitions=len(epsilon)))
mp.mp.dps=70
mpdesign=mp.matrix([[int(p==j) for j in range(1,6)]+[int(p>=cfg["switch"][cfg["clusters"].index(c)])]
                    for c,p in cells])
def exact_info(rho,m):
    r=mp.mpf(str(rho)); diag=(1-r)/m
    cov=mp.matrix([[r*(c==d)+diag*(i==j) for j,(d,t) in enumerate(cells)] for i,(c,p) in enumerate(cells)])
    return float(1/((mpdesign.T*cov**-1*mpdesign)**-1)[5,5])
cases=[]
for m,r in [(20,.08),(1000000000,.99999),(1000000000,.9999999),(1000000000,.99999999)]:
    with TemporaryDirectory() as folder:
        f=Path(folder)/"calendar.json"
        f.write_text(json.dumps(dict(cfg,icc=r,size=m,decay=1)))
        cp=subprocess.run([sys.executable,"wedge.py","inspect",f,"--mask","A shutdown"],
                          cwd=root,text=True,capture_output=True)
    g=exact_info(r,m)
    val=json.loads(cp.stdout)["information"] if cp.returncode==0 else None
    cases.append(dict(icc=r,size=m,exit_code=cp.returncode,stderr=cp.stderr,reference_information=g,
                      reported_information=val,relative_error=val/g-1 if val else None))
print(json.dumps(dict(trends=trends,covariance_cases=cases),indent=2))
