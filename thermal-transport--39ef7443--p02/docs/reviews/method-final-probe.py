"""Independent final method checks. Run from the project directory."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from choose import POLICIES, choose
from transport import Clouds, exact, make_clouds, solve

z=make_clouds("unequal",2,29)
cs,s=z.costs()
c,a,b=cs[0]/s,z.a,z.b
res=[solve(c,a,b,.01,32,m) for m in ("kernel","log")]
delta=abs(res[0]["feasible_linear"]-res[1]["feasible_linear"])
assert delta<1e-14 and res[0]["zeros"]==0
clock=[]
def add_clock():
    clock.append('clock')
    return len(clock)
orig_exp=np.exp
def traced_exp(x):
    clock.append('exp')
    return orig_exp(x)
with patch('transport.perf_counter', add_clock), patch('transport.np.exp', traced_exp):
    solve(c,a,b,.01,32,'kernel')
assert clock==['clock','exp','clock','exp'], clock
print("matched-start normalized error",delta,"timing event order",clock)
for d in (1,2):
    coords=np.zeros((2,d)); coords[1,0]=1.
    for change in [-8e-11,8e-11]:
        y=Clouds(coords,[.5+change,.5-change],coords,[.5,.5])
        expected=abs(y.a[0]-y.b[0])
        assert abs(exact(y,y.costs()[0][0])-expected)<2e-16
print("two signs and both dimensions of the small-mass LP case verified")

rng=np.random.default_rng(768)
worst=0.
checks=0
for j in range(16):
    x,y=rng.normal(size=(2,2,2))
    p,q=rng.uniform(.002,.998,2)
    cloud=Clouds(x,[p,1-p],y,[q,1-q])
    raw=(x[:,None,:]-y[None,:,:])**2
    D=raw.sum(2)
    endpoints=[max(0,p+q-1),min(p,q)]
    def linear(t):
        return t*D[0,0]+(p-t)*D[0,1]+(q-t)*D[1,0]+(1-p-q+t)*D[1,1]
    truth=min(map(linear,endpoints))
    assert abs(exact(cloud,D)-truth)<1e-12*max(1,truth)
    for budget in (38,39,41,64):
        for method in ('log','continuation'):
            for policy in POLICIES:
                v=choose(cloud,budget,policy,method)
                violation=max(0,v['lower']-truth,truth-v['upper'])/v['scale']
                worst=max(worst,violation)
                assert violation<2e-12 and v['entry_visits']==(2*budget+14)*4
                checks+=1
print("fresh 2x2 analytical endpoint checks",checks,"max normalized enclosure violation",worst)
groups=defaultdict(dict)
with open('evidence/v3/selection.csv') as f:
    for v in csv.DictReader(f):
        key=tuple(v[k] for k in ['family','dim','seed','budget','method'])
        assert int(v['entry_visits'])==(2*int(v['budget'])+14)*24*24
        assert min(float(v['excess']),float(v['slack']))>=-2e-12
        groups[key][v['policy']]=float(v['excess'])
assert len(groups)==240
for alt in ('cold','middle'):
    counts=Counter()
    for g in groups.values():
        diff=g['scan']-g[alt]
        counts["win" if diff < -1e-8 else "loss" if diff>1e-8 else "tie"]+=1
    print("scan relative to",alt,dict(counts))
