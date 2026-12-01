"""Run from a pinned Residual Ledger project directory."""
import csv,sys,itertools
from pathlib import Path
import numpy as np
from scipy import sparse
folder=Path.cwd();sys.path.insert(0,str(folder))
from experiment import build_system,solve
rows=list(csv.DictReader((folder/'evidence/runs.csv').open()))
lookup={(int(r['grid']),int(r['spread']),int(r['seed']),r['arm']):r for r in rows}
rs=np.random.default_rng(303)
assert len(lookup)==1024
assert all(int(r['products'])==int(r['steps'])+int(r['refreshes'])<=500 and int(r['refreshes'])<=1 for r in rows)
diff=[]; dis=[]
for n in (16,32):
 for sp in range(4):
  d=np.array([int(lookup[(n,sp,s,'early10')]['success'])-int(lookup[(n,sp,s,'late1')]['success']) for s in range(32)])
  dis.extend(d);diff.append(rs.choice(d,(7000,32)).mean(1))
print('all 1024 ledgers valid; differences (early only/late only)',sum(x==1 for x in dis),sum(x==-1 for x in dis),'effect pp',100*np.mean(dis),'CI independent RNG',np.quantile(np.mean(diff,axis=0)*100,[.025,.975]))
# Independently construct five point operator via Kronecker sum in long double.
for n,sp,seed in [(16,2,0),(32,1,29),(16,0,4),(32,3,20)]:
 scales,b,A=build_system(n,sp,seed)
 T=sparse.diags([-1.,2.,-1.],[-1,0,1],shape=(n,n));K=sparse.kronsum(T,T,format='csr').astype(np.longdouble)
 for arm in ['plain32','early10','late1','plain64']:
  x,row=solve(A,scales,b,arm,1e-5,500)
  d=scales.ravel().astype(np.longdouble);B=b.astype(np.longdouble)
  rr=np.linalg.norm(B-d*(K@(d*x.astype(np.longdouble))))/np.linalg.norm(B)
  assert int(rr<=1e-5)==int(lookup[(n,sp,seed,arm)]['success'])
  assert float(abs(rr-row['true_rel']))<1e-12
 print('all four Kronecker long-double residual classifications match',n,sp,seed)

# The extension uses a new independent seed range with paired caps on the same 256 systems.
for cap in (64,128,256,500,1000):
    cases=list(csv.DictReader((folder/"sensitivity"/f"cap-{cap}"/"runs.csv").open()))
    pairs={}
    for case in cases:
        key=tuple(int(case[k]) for k in ("grid","spread","seed"))
        assert 32<=key[2]<=63 and int(case["products"])<=cap
        assert int(case["success"])==(float(case["true_rel"])<=1e-5)
        assert case["arm"] not in pairs.setdefault(key,{})
        pairs[key][case["arm"]]=int(case["success"])
    assert len(pairs)==256 and all(len(x)==4 for x in pairs.values())
    delta=[v["early10"]-v["late1"] for v in pairs.values()]
    print("new seeds budget",cap,"effect pp",100*np.mean(delta),"early/late-only",
          delta.count(1),delta.count(-1))
d,b,A=build_system(16,2,0)
_,row=solve(A,d,b,"early10",1e-5,500)
print("no callback, final score measured",row["diagnostic_seconds"],row["final_score_seconds"])
assert row["diagnostic_seconds"]==0 and row["final_score_seconds"]>0

# Check a new ill-scaled system with the long-double independent operator at
# both an early cap and after the late trigger may have been used.
n,sp,seed=16,2,41
d,b,A=build_system(n,sp,seed)
T=sparse.diags([-1.,2.,-1.],[-1,0,1],shape=(n,n))
K=sparse.kronsum(T,T,format="csr").astype(np.longdouble)
scale=d.ravel().astype(np.longdouble)
B=b.astype(np.longdouble)
for cap in (64,500,1000):
    for arm in ("early10","late1"):
        x,row=solve(A,d,b,arm,1e-5,cap)
        rr=np.linalg.norm(B-scale*(K@(scale*x.astype(np.longdouble))))/np.linalg.norm(B)
        assert abs(float(rr)-row["true_rel"])<1e-12
    print("new-seed long-double residuals both match",n,sp,seed,cap)
