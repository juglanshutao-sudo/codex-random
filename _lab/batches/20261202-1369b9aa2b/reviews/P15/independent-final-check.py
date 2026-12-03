"""Run from the project root. SymPy only proposes factors for the independent Lucas proof."""
import copy
import json
import math
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

from sympy import factorint

ROOT = Path.cwd()
TARGET = 66990992482109972239851690247
HINTS = ROOT / "examples" / "chain-hints.json"

def build(target, *args):
    command = [sys.executable, "-IB", str(ROOT / "build.py"), str(target), *map(str, args)]
    result = subprocess.run(command, capture_output=True, text=True)
    doc = json.loads(result.stdout)
    assert result.returncode == (3 if doc["status"] == "inconclusive" else 0)
    return doc

def check_file(folder, target, doc, good):
    path = folder / "certificate.json"
    path.write_text(json.dumps(doc))
    cmd = [sys.executable, "-IB", "verify.py", str(target), "certificate.json"]
    proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True)
    assert proc.returncode == (0 if good else 1), (cmd,proc)
    return (proc.stdout + proc.stderr).strip()

@cache
def lucas(p):
    if p==2:
        return 1
    factors = {int(q): int(e) for q,e in factorint(p-1).items()}
    assert math.prod(q**e for q,e in factors.items()) == p-1
    assert all(2<=q<p and lucas(q) for q in factors)
    for g in range(2, p):
        if pow(g, p-1, p)==1 and all(pow(g,(p-1)//q,p)!=1 for q in factors):
            print("Lucas",p,"n-1",factors,"full-order base",g)
            return g
    raise AssertionError(p)

def chain(doc):
    node=doc["proof"]
    yield node
    while node["n"]!=2:
        (edge,)=node["factors"]
        node=edge["proof"]
        yield node

def main(folder):
    shutil.copy(ROOT / "verify.py",folder/"verify.py")
    small=build(47,"--trial",10,"--bases",0,"--hint",23)
    n=47
    branch=small
    while True:
        print("failed branch",n,branch["reason"],branch["F"],branch["R"],branch["retry"])
        if n==5: break
        (child,)=branch["attempted_factors"]
        n=child["q"]
        branch=child
    assert [small["reason"],branch["reason"],branch["bases_tried"]]==["child-inconclusive","witness-limit",0]
    assert "--bases" in " ".join(small["retry"]) and branch["F"]==4
    print("47 receipt",check_file(folder,47,small,False))
    retry=build(47,"--trial",10,"--bases",4,"--hint",23)
    assert lucas(47)
    print("47 retry",check_file(folder,47,retry,True))
    for target,args in [(211,["--trial",2]),(97,["--trial",2,"--bases",2]),
                        (TARGET,["--trial",2,"--nodes",7,"--hints",HINTS]),
                        (TARGET,["--trial",2,"--nodes",8,"--hint",6649890061754017494525679])]:
        doc=build(target,*args)
        assert doc["status"]=="inconclusive"
        print("limited",target,doc["reason"],doc["budget"],check_file(folder,target,doc,False))
    doc=build(TARGET,"--trial",2,"--nodes",8,"--hints",HINTS)
    assert doc==json.loads((ROOT/"examples/chain-proof.json").read_text())
    assert len(list(chain(doc)))==8 and TARGET.bit_length()==96
    assert lucas(TARGET)
    print("96-bit",check_file(folder,TARGET,doc,True))
    print("target mismatch",check_file(folder,TARGET-2,doc,False))
    for depth, original in enumerate(chain(doc)):
        for change in (["node"] if original["n"]==2 else ["node","exponent","base"]):
            corrupt=copy.deepcopy(doc)
            at=list(chain(corrupt))[depth]
            if change=="node":
                at["n"]+=1
            elif change=="exponent":
                at["factors"][0]["e"]+=1
            else:
                at["factors"][0]["a"]=at["n"]-1
                assert pow(at["n"]-1,at["n"]-1,at["n"])==1
            print("reopen mutation",depth,change,check_file(folder,TARGET,corrupt,False))
    print("isolated directory", sorted(f.name for f in folder.iterdir()))

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
