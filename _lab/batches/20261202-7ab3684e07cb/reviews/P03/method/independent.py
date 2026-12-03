"""Cross-check every registered case using replicated unit assignment, without freight.py imports."""
import csv,json,sys
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment as solve
from functools import lru_cache
from pathlib import Path
from collections import Counter
import subprocess
print("numpy",np.__version__,"scipy",scipy.__version__)
@lru_cache(None)
def spl(s): return tuple(int(x) for x in s.split('/'))
@lru_cache(None)
def entities(s):
    return np.repeat(np.arange(3),spl(s))
@lru_cache(None)
def matrix(row,col,fee):
    a=np.subtract.outer(np.arange(3),np.arange(3))**2
    a[row,col]+=fee
    return a
hist=Counter()
with Path("review-run/cases.csv").open() as f:
    for r in csv.DictReader(f):
        c=matrix(int(r['row']),int(r['col']),int(r['fee']))
        a,b=entities(r['supply']),entities(r['demand'])
        units=c[a[:,None],b]
        rows,cols=solve(units)
        opt=int(units[rows,cols].sum())
        # Ordered NW is monotone matching of the replicated units.
        ordered=int(np.trace(units))
        assert (ordered,opt,ordered-opt) == tuple(int(r[key]) for key in ['nw_cost','opt_cost','gap']),r
        hist[ordered-opt]+=1
print("independent assignment oracle",sum(hist.values()),"all conditional cost gaps:",dict(sorted(hist.items())))
def invoke(case):
    f=Path("review-independent.json")
    f.write_text(json.dumps(case))
    res=subprocess.run([sys.executable,'-B','freight.py',str(f)],text=True,capture_output=True)
    return res.returncode, json.loads(res.stdout) if res.stdout else res.stderr.strip()
a,b=[2,0,1],[1,1,1,0]
c=np.array([[0,9,2,7],[3,-9,5,8],[4,-1,8,-5]])
u,v=np.array([-2,7,6]),np.array([4,-3,-6,2])
code,j=invoke(dict(supply=a,demand=b,costs=c.tolist()))
code2,k=invoke(dict(supply=a,demand=b,costs=(c+u[:,None]+v).tolist()))
code3,t=invoke(dict(supply=b,demand=a,costs=c.T.tolist()))
assert code==code2==code3==0
assert j['gap']==k['gap']==t['gap']
assert j['optimum']['cost']+sum(u*a)+sum(v*b)==k['optimum']['cost']
assert np.array_equal(j['northwest']['table'],np.transpose(t['northwest']['table']))
for r in [j,k,t]:
    cost=r['input']['costs']; u1=r['dual']['row']; v1=r['dual']['col']
    assert all(u1[i]+v1[h]<=val for i,row in enumerate(cost) for h,val in enumerate(row))
    assert r['optimum']['cost']==r['dual']['value']
    print("transformed CLI case",json.dumps({key:r[key] for key in ['input','optimum','gap','dual']},sort_keys=True))
bad=invoke(dict(supply=[0],demand=[1],costs=[[0]])); print("invalid CLI",bad); assert bad[0]==2
