"""Read uniform draws and apply literal group deletions on the held-out labs."""
import csv
import json
from pathlib import Path
from statistics import NormalDist
import sys

import numpy as np

root=Path(sys.argv[1])/"evidence/v3/robust"
def table(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))
rules={(r['family'],int(r['n']),r['method']):r for r in table('cutoffs.csv')}
observed=table("differences.csv")
draws=np.load(root/"uniforms.npy")
u=(draws[1].astype(float)+.5)/2**32
u_tie=(draws[2].astype(float)+.5)/2**32
report=[]
for family in ("normal","three_point"):
    noise=(np.array([NormalDist().inv_cdf(v) for v in u.flat]).reshape(u.shape) if family=="normal"
           else np.where(u<.125,-2.,np.where(u>=.875,2.,0.)))
    for n in (5,10,20):
        x=noise[:,:n].copy()
        x[:,0]+=2.5
        centers=[np.median(x,axis=1,keepdims=True),
                 np.column_stack([np.median(np.delete(x,i,axis=1),axis=1) for i in range(n)])]
        flags=[]
        for c,key in zip(centers,("median_in","median_out")):
            score=np.abs(x-c)
            r=rules[family,n,key]
            q=float(r["cutoff"]);pr=float(r["tie_probability"])
            flags.append((score>q)|((score==q)&(u_tie[:,:n]<pr)))
        mismatch=int((flags[0][:,0]!=flags[1][:,0]).sum())
        stored=next(r for r in observed if (r['family'],r['n'],r['k'],r['group'],r['center'])==
                    (family,str(n),'1','shifted','median'))
        assert mismatch==int(stored["discordant"])
        report.append(dict(family=family,n=n,compared=len(x),mismatches=mismatch,
                           miss_in=int((~flags[0][:,0]).sum()),miss_out=int((~flags[1][:,0]).sum())))
print(json.dumps(report,indent=2))
