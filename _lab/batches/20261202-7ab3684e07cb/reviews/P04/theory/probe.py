"""Run from the P04 freeze with python -B /path/to/probe.py."""
import json
import math
import subprocess
import sys
from fractions import Fraction as F

def replay(a,n,x):
    args=[sys.executable,"-B","ledger.py","point","--root",str(a),"--degree",str(n),"--t-hex",x.hex()]
    result=subprocess.run(args,text=True,capture_output=True)
    print(str(a),n,x.hex(),"returncode",result.returncode,result.stderr.strip())
    if result.returncode: return
    t=F(x)
    c=[(-a)**(n-i)*(1-a)**i for i in range(n+1)]
    diffs=[F(float(z)) for z in c]
    # Bernstein to monomial conversion with rational forward differences.
    coeff=[]
    while diffs:
        coeff.append(math.comb(n,len(coeff))*diffs[0])
        diffs=[v-u for u,v in zip(diffs,diffs[1:])]
    q=F(0)
    for v in reversed(coeff): q=q*t+v
    p=(t-a)**n
    data=json.loads(result.stdout)
    for name,v in data.items():
        y=F(v["y"])
        assert F(v["p"])==p and F(v["q"])==q
        assert F(v['storage'])==q-p and F(v['evaluation'])==y-q and F(v['total'])==y-p
    print("independent P", float(p),"Q",float(q),"storage/abs(P)",float((q-p)/abs(p)) if p else None)
    return q/p if p else None

print(sys.version,"float_info",sys.float_info)
for a in (F(1,5),F(1,3),F(2,7),F(3,8)):
    ratios=[replay(a,9,float(a+d)) for d in (F(-1,256),F(1,4096),F(1,2**40))]
    assert len(set(ratios))==1 if a in (F(1,3),F(1,5),F(3,8)) else len(set(ratios))>1
replay(F(3,8),7,.375)
replay(F(2,7),20,float.fromhex("0x1p-1074"))
