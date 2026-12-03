"""Compare high precision CLI answers with an independent dyadic Fraction oracle."""
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys

def oracle(x,k,mode):
    unit=F(1,2**(k-1))
    z=x/unit
    if mode=="nearest":
        return round(z)*unit
    if z.denominator==1:
        return x
    lo=z.numerator//z.denominator
    return (lo if lo%2 else lo+1)*unit

def cli(g,p,q,mode,flag,value):
    return json.loads(subprocess.check_output([sys.executable,"-B","relay.py","locate","--grid-bits",str(g),
                     "--p",str(p),"--q",str(q),"--via",mode,flag,str(value)]))

samples=0
for g,p,q,cell in [(256,207,208,2**197+37),(256,207,209,2**197+38),(256,254,255,2**253-1),
                    (136,91,137,2**80),(185,11,24,713),(185,11,24,714)]:
    den=2**g
    for mode in ("nearest","odd"):
        row=cli(g,p,q,mode,"--cell",cell)
        mid=row["midpoint_tick"]
        bounds=row["interval"]
        points={mid,mid-1,mid+1,row["query"]["tick"]}
        if bounds:
            a,b=bounds["first_tick"],bounds["last_tick"]
            points.update([a-1,a,b,b+1])
        for tick in sorted(points):
            x=F(tick,den)
            if not 1<=x<2: continue
            out=cli(g,p,q,mode,"--x",x)
            direct=oracle(x,p,"nearest")
            via=oracle(oracle(x,q,mode),p,"nearest")
            expect=(via-direct)*2**(p-1)
            truth=out["query"]
            assert (F(truth["direct"]),F(truth["via"]),truth["signed_ulp"],out["inside_interval"])==(direct,via,expect,bool(expect))
            if q==24 and p==11:
                exact64=(x*2**52).denominator==1
                assert bool(truth["ieee_hex"]["source_binary64"])==exact64
            samples+=1
        print(g,p,q,"cell parity",cell%2,mode,"width",b-a+1 if bounds else 0,"witness sign",row["query"]["signed_ulp"])
print("independently matched queries",samples)
out=subprocess.check_output([sys.executable,"-B","make_ieee_fixtures.py"])
assert out==Path("examples/binary32-to-binary16.jsonl").read_bytes()
print("IEEE fixtures regenerated",len(out.splitlines()))
