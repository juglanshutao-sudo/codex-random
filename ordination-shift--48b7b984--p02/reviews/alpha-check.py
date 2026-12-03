"""Rebuild both 2-D maps from one eigendecomposition (using B + cJ), without importing ordination."""
import json
import numpy as np
from collections import Counter
import subprocess,sys
from pathlib import Path
cases=json.loads(Path("data/matrices.json").read_text())["cases"]
def norm(a): return np.linalg.norm(a)
def nn(a):
    a=a.copy(); cap=a.max()*1e-10; np.fill_diagonal(a,np.inf)
    return a<=a.min(1)[:,None]+cap
def stress(a,b): return norm(a-b)/norm(a)
cnt_r,cnt_n=Counter(),Counter()
for item in cases:
    a=np.array(item["distances"]); n=len(a); J=np.eye(n)-np.ones((n,n))/n
    v,u=np.linalg.eigh(-.5*J@a**2@J); c=max(0,-v[0]) if v[0] < -1e-10*np.max(abs(v)) else 0.
    maps=[]
    for shift in (0,c):
        x=u[:,-2:]*np.sqrt(v[-2:]+shift)
        maps.append(np.linalg.norm(x[:,None]-x[None,:],axis=2))
    ds=stress(a,maps[1])-stress(a,maps[0])
    dn=sum(np.all(nn(maps[1])==nn(a),axis=1))-sum(np.all(nn(maps[0])==nn(a),axis=1))
    cnt_r[int(np.sign(ds)) if abs(ds)>1e-10 else 0]+=1
    cnt_n[int(np.sign(dn))]+=1
print("2D stress delta signs",cnt_r,"neighbor delta signs",cnt_n)
r=json.loads(subprocess.check_output([sys.executable,"ordination.py","data/cycle.csv","-k","2"]))
for method in ("positive","lingoes"):
    m=np.array(r[method]["map_distance"])
    print("cycle",method,"raw / corrected-target / reported target",stress(np.array(r["raw_distance"]),m),stress(np.array(r["target_distance"]),m),r[method]["map_stress_target"])
