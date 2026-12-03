"""Test the public squares CLI against lattice points, with no factorization routine."""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

project=Path(sys.argv[1]).resolve()
def run(*args):
    return subprocess.run([sys.executable,"-B","gaussian.py",*map(str,args)],cwd=project,text=True,capture_output=True)

def verify(n):
    proc=run("squares",n,"--json")
    assert proc.returncode==0
    doc=json.loads(proc.stdout)
    pairs=[]
    count=0
    for x in range(math.isqrt(n//2)+1):
        yy=n-x*x
        y=math.isqrt(yy)
        if y*y==yy:
            pairs.append([x,y])
            count += len({(a*sign_a,b*sign_b) for a,b in [(x,y),(y,x)] for sign_a in (1,-1) for sign_b in (1,-1)})
    assert doc["pairs"]==pairs and doc["signed_count"]==count and doc["n"]==n
    p=doc["obstruction"]
    if pairs:
        assert p is None
    else:
        assert p%4==3 and all(p % d for d in range(2,math.isqrt(p)+1))
        m=n
        e=0
        while m%p==0:
            e+=1
            m//=p
        assert e%2==1
    return pairs,count,p

print("Python",sys.version.split()[0])
rng=random.Random(325409)
norms=list(range(0,35))+rng.sample(range(10001,800000),50)+[325,409,5**12,3**25,999_999_999_999,1_000_000_000_000,999_999_000_001,2*699_999**2]
feasible=0
for n in norms:
    pairs,count,obstruction=verify(n)
    feasible+=bool(pairs)
    if n in [0,1,2,3,325,409,5**12,1_000_000_000_000]:
        print("n",n,"pairs",pairs,"signed_count",count,"obstruction",obstruction)
print("independent CLI lattice scans",len(norms),"representable",feasible,"impossible",len(norms)-feasible)
for n in (-1,10**12+1):
    res=run("squares",n)
    assert res.returncode==2
    print("outside",n,"exit",res.returncode)
for sign in (1,-1):
    result=run("factor",111,sign*78)
    assert result.returncode==0
    text=result.stdout
    assert all(s in text for s in ("15133","409 = 20² + 3²","257","59")) if sign==1 else "3+20i" in text
    print("input",111,sign*78,"p=409 branches",[line.strip() for line in text.splitlines() if "→" in line and ("3+20i" in line or "20+3i" in line)])
