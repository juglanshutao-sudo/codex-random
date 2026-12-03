"""Bare CLI cross-checked with a closed-form Green kernel on every fixed-support subset."""
import csv
from fractions import Fraction as F
from itertools import accumulate
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
def energy(u,k,p):
    return sum(stiff*(b-a)**2/2 for stiff,a,b in zip(k,u,u[1:]))+sum(v*load for v,load in zip(u[1:],p))
def reactions(u,k,p):
    # Energy is quadratic. Central differences at unit offsets give the exact derivative.
    out=[]
    for i in range(1,len(u)-1):
        high=list(u);low=list(u)
        high[i]+=1;low[i]-=1
        out.append((energy(high,k,p)-energy(low,k,p))/2)
    return out
def reference(data):
    ends,k,p,h=(list(map(F,data[key])) for key in ("ends","k","p","h"))
    n=len(p)
    s=list(accumulate((1/v for v in k),initial=F(0)))
    def extension(mask):
        knots=[0]+[i+1 for i in range(n) if mask>>i&1]+[n+1]
        u=[ends[0],*h,ends[1]]
        for a,b in zip(knots,knots[1:]):
            width=s[b]-s[a]
            for i in range(a+1,b):
                chord=((s[b]-s[i])*u[a]+(s[i]-s[a])*u[b])/width
                sag=sum(p[j-1]*(s[min(i,j)]-s[a])*(s[b]-s[max(i,j)])/width for j in range(a+1,b))
                u[i]=chord-sag
        return u
    by_energy=[]
    for mask in range(2**n):
        u=extension(mask)
        if all(x>=o for x,o in zip(u[1:],h)): by_energy.append((energy(u,k,p),u))
    best,u=min(by_energy)
    assert all(v==u for E,v in by_energy if E==best)
    r=reactions(u,k,p)
    assert all(x>=o and v>=0 and (x-o)*v==0 for x,o,v in zip(u[1:],h,r))
    free=extension(0)
    clip=[ends[0],*[max(v,o) for v,o in zip(free[1:],h)],ends[1]]
    return u,r,clip,reactions(clip,k,p),energy(clip,k,p)-best
def cli(data,tmp):
    t=Path(tmp)/"input.json"
    t.write_text(json.dumps(data))
    return json.loads(subprocess.check_output([sys.executable,"-B","string_lab.py",str(t),"--oracle"],cwd=root))
rng=random.Random(4816)
cases={
    "spike":{"ends":[0,0],"k":[1]*4,"p":[0]*3,"h":[1,0,0]},
    "clear":{"ends":[0,1],"k":[2,3,1],"p":[1,2],"h":[-5,-5]},
    "all-bearing":{"ends":[0,0],"k":[1]*5,"p":[1,2,3,4],"h":[0]*4},
    "light-touch":{"ends":[0,0],"k":[1]*4,"p":[0]*3,"h":[1,"2/3",-1]},
    "graded":{"ends":[0,0],"k":[1,4,"1/2",2],"p":[0]*3,"h":[1,0,0]}
}
for n in range(1,9):
    for j in range(3):
        def draw(lo,hi):
            return str(F(rng.randint(lo,hi),rng.randint(1,7)))
        cases[f"n{n}-{j}"]={"ends":[draw(-8,8),draw(-8,8)],"k":[draw(1,10) for _ in range(n+1)],"p":[draw(0,8) for _ in range(n)],"h":[draw(-8,8) for _ in range(n)]}
with tempfile.TemporaryDirectory() as tmp:
    for name,data in cases.items():
        out=cli(data,tmp)
        u,r,clip,cr,gap=reference(data)
        assert u==list(map(F,out["envelope"]["u"]))==list(map(F,out["oracle"]["u"]))
        assert r==list(map(F,out["envelope"]["r"]))==list(map(F,out["oracle"]["r"]))
        assert cr==list(map(F,out["clip"]["r"])) and gap==F(out["clip"]["energy"])-F(out["envelope"]["energy"])
        if name in ("spike","clear","all-bearing","light-touch","graded"):
            print(name,"u",*map(str,u),"r",*map(str,r),"clip-r",*map(str,cr),"excess E",gap,"states",out["envelope"]["state"])
    dest=Path(tmp)/"study"
    subprocess.run([sys.executable,"-B","study.py",str(dest)],cwd=root,check=True)
    for f in dest.iterdir(): assert f.read_bytes()==(root/"evidence"/f.name).read_bytes()
    print("fresh CLI checks",len(cases),"new random rational samples",len(cases)-5,"author study matched four files")
    with (dest/"grid.csv").open() as f:
        rows=list(csv.DictReader(f))
    min_r,comp,excess=F(0),F(0),F(0)
    good=0
    for row in rows:
        data={"ends":[0,0],**{key:row[key].split() for key in ("k","p","h")}}
        u,r,cl,cr,gap=reference(data)
        assert u==list(map(F,row["envelope_u"].split())) and r==list(map(F,row["envelope_r"].split()))
        gs=[v-F(h) for v,h in zip(cl[1:],data["h"])]
        good+=int(all(v>=0 and v*g==0 for v,g in zip(cr,gs)))
        min_r=min(min_r,*cr)
        comp=max(comp,*[abs(v*g) for v,g in zip(cr,gs)])
        excess=max(excess,gap)
    print("independent grid",len(rows),"passing clips",good,"minimum clip reaction",min_r,"max complementary product",comp,"maximum excess energy",excess)
