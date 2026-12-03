"""Audit archived and local real-axis endpoints before evaluating central differences."""
import csv
from decimal import Decimal, localcontext
import io
import json
import math
from pathlib import Path
import struct
import subprocess

ROOT=Path(__file__).resolve().parent

def cast(x,p):
    return struct.unpack("!f",struct.pack("!f",x))[0] if p=="binary32" else x

def ulps(a,b,p):
    form,bits=("!f","!I") if p=="binary32" else ("!d","!Q")
    return abs(struct.unpack(bits,struct.pack(form,a))[0]-struct.unpack(bits,struct.pack(form,b))[0])

def validate(r):
    p,name=r["precision"],r["case"]
    q=lambda v:cast(v,p)
    x=q(float(r["x_requested"]))
    h=q(float("1e-"+r["k"]))
    assert float(r["x"])==x and float(r["h"])==h
    assert float(r["x_left"])==q(x-h) and float(r["x_right"])==q(x+h)
    for arm in "ab":
        fm,fp=[float(r[k+"_"+arm]) for k in ("fminus","fplus")]
        for rounded,endpoint in ((q(x-h),fm),(q(x+h),fp)):
            if name=="exponential":
                with localcontext() as ctx:
                    ctx.prec=160
                    ref=q(float((4*Decimal.from_float(rounded)).exp()))
                assert ulps(ref,endpoint,p)<=1,(r["case"],r["k"],endpoint,ref)
            else:
                reference=q(rounded*rounded) if name in ("square","tilted","invisible") else abs(rounded)
                assert endpoint==reference
        assert float(r["central_"+arm])==q(q(fp-fm)/q(2*h)),(x,h,arm,fm,fp)
    assert all(r[k+"_a"]==r[k+"_b"] for k in ("fplus","fminus","central"))

def main():
    frozen=list(csv.DictReader((ROOT/"evidence/grid.csv").read_text().splitlines()))
    raw=subprocess.check_output(["node",str(ROOT/"cli.js"),"sweep","--matrix"],text=True)
    local=list(csv.DictReader(io.StringIO(raw)))
    assert len(frozen)==len(local)==522
    diffs=[]
    for s,r in zip(frozen,local):
        assert all(s[k]==r[k] for k in ("case","precision","x","k"))
        validate(s)
        validate(r)
        fs,fl=[float(a["central_a"]) for a in (s,r)]
        if fs!=fl:
            assert r["case"]=="exponential"
            plus=float(r["fplus_a"])-float(s["fplus_a"])
            minus=float(r["fminus_a"])-float(s["fminus_a"])
            assert plus or minus
            expected=(plus-minus)/(2*float(r["h"]))
            assert abs((fl-fs)-expected)<=2*(math.ulp(fl)+math.ulp(fs))
            diffs.append(dict(x=r["x"],k=r["k"],precision=r["precision"],df_plus=plus,df_minus=minus,dc_gap=fl-fs))
    for field in ("central_a","fplus_a"):
        poison=dict(frozen[-1])
        poison[field]=str(float(poison[field])+1)
        try: validate(poison)
        except AssertionError: pass
        else: raise AssertionError("undetected mutation "+field)
    print(json.dumps({"verified":522,"local_endpoint_differences":diffs},indent=2))

if __name__=="__main__":main()
