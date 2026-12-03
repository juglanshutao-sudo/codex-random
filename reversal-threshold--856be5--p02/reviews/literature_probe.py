"""Independent V1 audit by /root/review_literature. Run at the project root."""
import csv
import gzip
import itertools
import json
import subprocess
import sys
import tempfile
import numpy as np

rows = list(csv.DictReader(open("demo/study/replicates.csv")))
primary = [r for r in rows if (r["threshold"],r["trials"],r["step"],r["fit_multiplier"]) == ("7.5","40","1","1")]
assert len(primary)==300
cell = primary[0]["cell"]
key = lambda r: int(r["rep"])
target = 1/np.sqrt(2)
grid = np.arange(801)/100
off = np.log((target-.5)/(.98-target))
rev, ml = [], []
with gzip.open("demo/study/trials.csv.gz","rt") as raw:
    data = (r for r in csv.DictReader(raw) if r["cell"] == cell)
    for rep, group in itertools.groupby(data,key):
        group = list(group)
        x = np.array([float(r["level"]) for r in group])
        y = np.array([int(r["correct"]) for r in group])
        move = np.diff(x)
        ix = np.flatnonzero(move)
        turns = ix[1:][np.sign(move[ix[1:]]) != np.sign(move[ix[:-1]])]
        r = x[turns[2:]].mean()
        p = .5 + .48/(1+np.exp(-(.9*(x[:,None]-grid)+off)))
        m = grid[np.where(y[:,None]==1,np.log(p),np.log1p(-p)).sum(axis=0).argmax()]
        assert abs(r-float(primary[rep]["reversal_est"]))<1e-12
        assert abs(m-float(primary[rep]["mle_est"]))<1e-12
        rev.append(r)
        ml.append(m)
rev,ml=np.array(rev)-7.5,np.array(ml)-7.5
delta=lambda r,m:np.sqrt(np.mean(m*m,axis=-1))-np.sqrt(np.mean(r*r,axis=-1))
ix=np.random.default_rng(728).integers(300,size=(8000,300))
print("primary",len(rev),"upper",sum(ml==.5),"bias",rev.mean(),ml.mean(),"delta",delta(rev,ml),"independent 8000 boot",np.quantile(delta(rev[ix],ml[ix]),[.025,.975]))
for seed in ("20263906","20261477"):
    print("countercase",[(r["seed"],r["reversals"],r["reversal_est"],r["mle_est"]) for r in rows if r["seed"]==seed and r["fit_multiplier"]=="1"])
with tempfile.TemporaryDirectory() as tmp:
    output=json.loads(subprocess.check_output([sys.executable,"lab.py","trace","--slope","1e-12","--trials","1","--seed","17","--out",tmp,"--no-plot"]))
    vals=np.loadtxt(tmp+"/profile.csv",delimiter=",",skiprows=1)
    print("weak slope",output["mle_est"],output["mle_status"],"exact maximum grid entries",sum(vals[:,1]==vals[:,1].max()),"first and last rows",vals[[0,-1],:].tolist())
