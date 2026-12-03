"""Independent finite semantic check and public CLI certificate replay; run in project root."""
import copy
import json
import subprocess
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

def cli(*args):
    p=subprocess.run([sys.executable,"-B","descent.py",*map(str,args)],capture_output=True,text=True)
    return p.returncode,json.loads(p.stdout if not p.returncode else p.stderr)

def successors(op,x):
    if op=="return": return []
    if op=="copy": return [x]
    if op=="zero": return [0]
    if op=="pred": return [x-1]
    return list(range(5))

def cycles(z,p):
    def search(x,active):
        if x in active: return True
        return any(search(n,active|{x}) for n in successors(z if x==0 else p,x))
    return any(search(x,set()) for x in range(5))

def rule(op,g):
    if op=="return": return {"when":g,"return":"x"}
    expr={"copy":"x","zero":0,"pred":{"pred":"x"},"any":{"any":True}}[op]
    return {"when":g,"call":"f","args":[expr]}

with TemporaryDirectory() as d:
    src=Path(d)/"p.json"
    cert=Path(d)/"c.json"
    totals={}
    for z,p in product(("return","copy","zero","any"),("return","copy","zero","pred","any")):
        src.write_text(json.dumps({"functions":{"f":{"params":["x"],"rules":[rule(z,{"x":"zero"}),rule(p,{"x":"pos"}),rule("return",{})]}}}))
        code,analysis=cli("analyze",src)
        assert code==0
        cert.write_text(json.dumps(analysis))
        assert cli("verify",src,cert)[1]["verified"]
        loop=cycles(z,p)
        key=(analysis["status"],loop)
        totals[key]=totals.get(key,0)+1
        if key==("proved",True): raise AssertionError((z,p))
        if (z,p)==("return","zero"):
            print("positive -> constant zero then return",analysis["status"],analysis["witness"],cli("run",src,"f","--args","[4]")[1]["trace"])
    print("20 source programs: (status, finite cycle) counts",totals)
    weave="samples/weave.json"
    for n in (1,12,13,14):
        _,r=cli("analyze",weave,"--budget",n)
        cert.write_text(json.dumps(r))
        print("weave budget",n,cli("verify",weave,cert))
    print("node 7",cli("explain",weave,cert,7)[1])
    for name,fn in [("erase-last",lambda v:v["table"].pop()),("drop-diagonal",lambda v:v["idempotents"][0].update(strict_diagonal=[])),("self-prefix",lambda v:v["table"][0].update(prefix=0)),("invent-status",lambda v:v.update(status="criterion-unproved"))]:
        corrupt=copy.deepcopy(r); fn(corrupt); cert.write_text(json.dumps(corrupt))
        print(name,cli("verify",weave,cert))
    for x in (0,5):
        _,r=cli("run","samples/shadow.json","count","--args",json.dumps([x]))
        print("shadow",x,r["status"],len(r["trace"]),r["value"])
    print("unguarded pred",cli("analyze","samples/invalid-pred.json"))
    for sample in ("samples/choice.json","samples/parallel.json"):
        print(sample,cli("analyze",sample)[1]["status"])
