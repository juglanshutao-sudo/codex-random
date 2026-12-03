"""Run with cwd set to the extracted V1 project."""
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

def run(*args, expected=0, quiet=False):
    res=subprocess.run(["python3","-B","forge.py",*args],capture_output=True,text=True)
    assert res.returncode==expected, (args,res)
    if not quiet:print("$ python3 -B forge.py",*args,"rc",res.returncode,(res.stdout+res.stderr).strip())

with tempfile.TemporaryDirectory(prefix="forge-review-") as tmp:
    d=Path(tmp)
    case, cert, bad = (d/name for name in ["input.json","cert.json","bad.json"])
    # C2 × C2 with xy=yx and x²=y²=1. Its four normal forms follow from two parities.
    alphabet=["🍐","李"]
    x,y=alphabet
    words=["".join(w) for n in range(6) for w in itertools.product(alphabet,repeat=n)]
    for k in range(0,len(words),16):
        obj=dict(alphabet=alphabet,equations=[[x+x,""],[y+y,""],[y+x,x+y]],words=words[k:k+16])
        case.write_text(json.dumps(obj,ensure_ascii=False))
        run("run",case,"-o",cert,quiet=True)
        run("verify",cert,"--against",case,quiet=True)
        report=json.loads(cert.read_text())
        assert report["status"]=="closed"
        for q in report["queries"]:
            w=q["word"]
            assert q["status"]=="canonical" and q["end"]==x*(w.count(x)%2)+y*(w.count(y)%2)
    print("C2 × C2: all 63 strings of length 0..5 agree with independent two-parity normal forms")
    run("run","examples/chain.json","-o",cert)
    run("explain",cert,"--against","examples/chain.json")
    run("verify",cert,"--against","examples/chain.json")
    run("verify",cert,"--against",case,expected=2)
    rep=json.loads(cert.read_text());rep["rounds"][-1]["visits"].pop()
    bad.write_text(json.dumps(rep));run("verify",bad,expected=2)
    case.write_text("null")
    # Records observed V1 output for both requested binding actions.
    run("verify",cert,"--against",case)
    run("explain",cert,"--against",case)
    for literal in ("[]","{}",'{"alphabet":[]}'):
        case.write_text(literal);run("verify",cert,"--against",case,expected=2)
    run("run","examples/budget.json","-o",cert)
    run("explain",cert,"--against","examples/budget.json")
