"""Independent checks for the complete saved matrix. Requires Python 3.9+ and Node 18+."""
import cmath
import csv
from decimal import Decimal, localcontext
import io
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from spike import run as v0

ROOT=Path(__file__).resolve().parent
NODE=shutil.which("node")
if not NODE:
    raise SystemExit("verify.py requires Node.js 18+ on PATH")

def cli(*args):
    return subprocess.check_output([NODE,str(ROOT/"cli.js"),*map(str,args)],text=True)

def cast(x,precision):
    return struct.unpack("!f",struct.pack("!f",x))[0] if precision=="binary32" else x

def reference(name,x):
    with localcontext() as ctx:
        ctx.prec=160
        t=Decimal.from_float(x)
        d=abs(t)*Decimal("1e-45") if t and name!="exponential" else Decimal("1e-45")
        f={"square":lambda v:v*v,"absolute":abs,"exponential":lambda v:(4*v).exp()}[name]
        centered=(f(t+d)-f(t-d))/(2*d)
        true=2*t if name=="square" else 4*(4*t).exp() if name=="exponential" else (Decimal(1 if t>0 else -1) if t else None)
        return true,centered

def close(value,expected,rel=3e-14,atol=0.):
    assert math.isclose(value,expected,rel_tol=rel,abs_tol=atol), (value,expected,rel,atol)

def verify():
    assert v0()==json.loads((ROOT/"evidence/v0.json").read_text())
    rows=list(csv.DictReader(io.StringIO(cli("sweep","--matrix"))))
    saved=list(csv.DictReader((ROOT/"evidence/grid.csv").read_text().splitlines()))
    assert len(rows)==len(saved)==522
    expected={(case,p,x,k) for case in ("square","absolute","exponential")
              for p in ("binary64","binary32") for x in (-2,0,2) for k in range(2,31)}
    assert {(r["case"],r["precision"],float(r["x"]),int(r["k"])) for r in rows}==expected
    for r,s in zip(rows,saved):
        name,p,x,k=r["case"],r["precision"],float(r["x"]),int(r["k"])
        q=lambda num:cast(num,p)
        h=q(float("1e-"+str(k)))
        left,right=q(x-h),q(x+h)
        true,oracle=reference(name,x)
        if true is not None:
            with localcontext() as c:
                c.prec=160
                assert abs(true-oracle)<Decimal("1e-85")*max(1,abs(true))
            close(float(r["truth"]),float(true))
        else:
            assert oracle==0 and r["truth"]==""
        for key,value in dict(x_left=left,x_right=right,dx_minus=x-left,dx_plus=right-x,h=h).items():
            assert float(r[key])==value
        native=lambda z:z*z if name=="square" else (-z if z.real<0 else z) if name=="absolute" else cmath.exp(4*z)
        real=lambda t:t*t if name=="square" else abs(t) if name=="absolute" else math.exp(4*t)
        for a in "ab":
            fm,fp=(float(r[f"{field}_{a}"]) for field in ("fminus","fplus"))
            cs,cd=(float(r[f"{field}_{a}"]) for field in ("cs","central"))
            assert cd==q(q(fp-fm)/q(2*h))
            for n,ref in ((fm,q(real(left))),(fp,q(real(right)))):
                close(n,ref)
            known=(native(complex(x,h)).imag/h) if a=="a" else 0.
            close(cs,known,3e-7 if p=="binary32" else 3e-14)
            for key,val in (("cs",cs),("central",cd)):
                err=r[f"{key}_error_{a}"]
                if true is None: assert err==""
                else: assert float(err)==abs(val-float(r["truth"]))
        assert all(r[f"{f}_a"]==r[f"{f}_b"] for f in ("fminus","fplus","central"))
        # A near-cancelled difference varies by the ulps of its two inputs across libm builds.
        for key in s:
            if r[key]==s[key]: continue
            assert key not in ("case","precision","x_requested","x","k")
            actual,old=float(r[key]),float(s[key])
            budget=0.
            if key.startswith("central"):
                budget=(math.ulp(float(r["fplus_a"]))+math.ulp(float(r["fminus_a"])))/h
            if "_error_" in key and r["truth"]:
                budget+=4*math.ulp(float(r["truth"]))
            close(actual,old,5e-14,budget)
    def point(name="square",x=2,k=20,p="binary64"):
        return json.loads(cli("point","--case",name,"--x",x,"--k",k,"--precision",p))
    s=point(); r=s["point"]
    assert s["stable"]=={"a":[],"b":[[2,30]]} and (r["cs_a"],r["cs_b"],r["central_a"])==(4,0,0)
    assert [n["im"] for n in r["traces"]["b"]]==[r["h"],-r["h"],0]
    assert [n["lost"] for n in r["traces"]["b"]]==[False,False,True]
    assert point(x=0)["point"]["traces"]["a"][-1]["lost"]
    assert point(x=0)["stable"]["b"]==[]
    assert point("absolute",0)["truth"] is None and point("absolute",-2)["point"]["cs_a"]==-1
    assert point("absolute","1e-300",20,"binary32")["truth"] is None
    assert point("exponential",2,2)["point"]["cs_error_a"]>1
    assert point("exponential",2,20)["point"]["cs_error_a"]<1e-10
    assert point("square",2,7,"binary32")["point"]["dx_minus"]>0
    assert point("square",2,7,"binary32")["point"]["dx_plus"]==0
    for args in (("--x","NaN"),("--x","9"),("--case","none"),("--k","31"),("--precision","binary16")):
        cp=subprocess.run([NODE,str(ROOT/"cli.js"),"point",*args],capture_output=True,text=True)
        assert cp.returncode==2 and "输入错误" in cp.stderr
    # Check compatibility entry point.
    snap=subprocess.check_output([sys.executable,str(ROOT/"lab.py"),"point","--x","-2"],text=True)
    assert json.loads(snap)["truth"]==-4
    subprocess.run([NODE,str(ROOT/"test-v2.js")],check=True)
    subprocess.run([sys.executable,str(ROOT/"audit-endpoints.py")],check=True)
    subprocess.run([NODE,str(ROOT/"test-v3.js")],check=True)
    alpha_csv=cli("sweep","--alpha-grid")
    assert alpha_csv==(ROOT/"evidence/alpha-grid.csv").read_text()
    print("PASS: alpha sweep matches 1740 archived rows")
    print("PASS: 522/522 rows, Decimal 160-digit real central differences, native complex reference, fair endpoints, trace provenance, cusp, precision, stationarity and CLI validation.")

if __name__=="__main__":
    verify()
