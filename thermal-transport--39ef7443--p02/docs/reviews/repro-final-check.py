"""Verify fresh rectangular clouds with a two-destination analytic optimum."""
import csv
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np
from choose import choose
from transport import Clouds,exact

path=Path(sys.argv[1])
with path.open() as source, Path('evidence/v3/selection.csv').open() as baseline:
    result=list(csv.DictReader(source))
    frozen=list(csv.DictReader(baseline))
assert len(result)==len(frozen)==720
for a,b in zip(result,frozen):
    assert all(a[k]==b[k] for k in a if k!='seconds')
counts=defaultdict(list)
for a in result:
    counts[tuple(a[k] for k in ('family','dim','seed','budget','method'))].append(a)
for baseline in ('cold','middle'):
    diff=[]
    for cases in counts.values():
        r={k['policy']:k for k in cases}
        assert len(set(k['entry_visits'] for k in cases))==1
        diff.append(float(r['scan']['excess'])-float(r[baseline]['excess']))
    print(baseline,'scan win/loss/tie',sum(x< -1e-8 for x in diff),sum(x>1e-8 for x in diff),sum(abs(x)<=1e-8 for x in diff))
lows,ups,lp=[],[],[]
for seed in range(71,95):
    rng=np.random.default_rng(seed)
    x,y=rng.normal(size=(5,2)),rng.normal(size=(2,2))
    a,b=rng.dirichlet(np.ones(5)),rng.dirichlet([1.,1.])
    cloud=Clouds(x,a,y,b)
    c=((x[:,None,:]-y[None,:,:])**2).sum(2)
    # Fill destination 0 in order of incremental cost over sending everything to 1.
    delta=c[:,0]-c[:,1]
    order=np.argsort(delta)
    capacity=b[0]
    truth=a@c[:,1]
    for i in order:
        assign=min(a[i],capacity)
        truth+=assign*delta[i]
        capacity-=assign
    lp.append(abs(exact(cloud,c)-truth))
    for method in ('log','continuation'):
        for policy in ('scan','middle','cold'):
            sol=choose(cloud,64,policy,method)
            lows.append(truth-sol['lower'])
            ups.append(sol['upper']-truth)
            assert sol['entry_visits']==(2*64+2+12)*10
print('24 off-grid 5×2 problems, 144 selectors: minimum true-minus-lower, upper-minus-true, max LP error',min(lows),min(ups),max(lp))
assert min(lows)>-5e-13 and min(ups)>-5e-13 and max(lp)<5e-13
