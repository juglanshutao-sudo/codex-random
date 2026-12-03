"""Validate frame theory from beta order statistics; compare disjoint Monte Carlo draws."""
import csv
import gzip
import json
from pathlib import Path
import numpy as np
from scipy.special import betainc

with open("examples/abalone_pairs.csv") as f:
    data = list(csv.DictReader(f))
key = np.array([float(r["whole_weight"]) for r in data])
_, groups, counts = np.unique(key,return_inverse=True,return_counts=True)
edges = np.r_[0,counts.cumsum()/len(key)]
rng = np.random.default_rng(2026120302)
for target, path in [("viscera_weight", "weight"), ("rings", "rings")]:
    y = np.array([float(r[target]) for r in data])
    cells = np.bincount(groups, weights=y)/counts
    # The j-th uniform order statistic is beta(j,6-j); intervals correspond to tied keys.
    rank_means = np.array([np.diff(betainc(j,6-j,edges)) @ cells for j in range(1,6)])
    theoretical = (1-np.var(rank_means)/np.var(y))*31/25
    s = json.loads(Path("evidence/v3",path,"summary.json").read_text())
    assert np.isclose(theoretical,s["theoretical_equal_budget"],rtol=1e-13)
    with gzip.open(Path("evidence/v3",path,"estimates.csv.gz"),"rt") as f:
        raw = list(csv.DictReader(f))
    a,b = [(np.array([float(r[m]) for r in raw])-y.mean())**2 for m in ("rss","srs_budget")]
    se = np.std(a/a.mean()-b/b.mean(),ddof=1)/np.sqrt(len(a))
    estimate = a.mean()/b.mean()
    interval = estimate*np.exp(np.array([-1,1])*1.96*se)
    assert np.allclose(interval,s["ratios"]["equal_budget"]["ci95"],rtol=1e-13)
    # A fresh disjoint survey simulation with independent SRS draws and stable ties.
    cases = 20000
    rss, srs = [], []
    for _ in range(cases//500):
        ids = rng.integers(len(y),size=(500,5,5,5))
        sort = np.argsort(key[ids],axis=-1,kind="stable")
        ranked = np.take_along_axis(ids,sort,axis=-1)
        rss.extend(y[ranked[:,:,np.arange(5),np.arange(5)]].mean((1,2)))
        srs.extend(y[rng.integers(len(y),size=(500,31))].mean(1))
    a,b = [(np.array(x)-y.mean())**2 for x in (rss,srs)]
    mc = a.mean()/b.mean()
    mcse = np.std(a/a.mean()-b/b.mean(),ddof=1)/np.sqrt(cases)
    assert abs(np.log(mc/theoretical)) < 4*mcse
    print(target,"rows",len(y),"levels",len(cells),"exact budget theory",theoretical,
          "saved MC",estimate,interval.tolist(),"fresh MC",mc,"log MCSE",mcse)
