"""Independent final CLI checks for P15. No imports from the product."""
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
def rule(name, head, *need):
    return {"id":name, "head":head, "requires":list(need)}
def write(path,obj):
    path.write_text(json.dumps(obj))
def cli(*args, code=0):
    p=subprocess.run([sys.executable,"-B",str(ROOT/"trail.py"),*map(str,args)],capture_output=True,text=True,cwd=ROOT)
    assert p.returncode==code,(args,p.returncode,p.stdout,p.stderr)
    return p.stdout or p.stderr

def run(d):
    src, cert = d/"five heads.json",d/"proof.json"
    write(src,{"goal":"H(Int,Int)","instances":[
        rule("general","H(?x,?y)"),rule("diagonal","H(?x,?x)","Ok(?x)"),
        rule("twin","H(?z,?z)"),rule("left","H(Int,?x)"),
        rule("right","H(?x,Int)","Missing(?x)"),rule("works","Ok(Int)")]})
    assert json.loads(cli("solve",src,code=1))["tree"]["status"]=="ambiguous"
    explanation=cli("explain",src)
    atoms=["Int","Byte","Char"]
    points=set(product(atoms, repeat=2))
    sets={"general": points, "diagonal":{(a,a) for a in atoms}, "twin":{(a,a) for a in atoms},
          "left":{("Int",a) for a in atoms}, "right":{(a,"Int") for a in atoms}}
    expected=[]
    for a,b in combinations(sorted(sets),2):
        if sets[a]==sets[b]: term=f"{a} and {b} are equivalent up to variable renaming"
        elif sets[a]<sets[b]: term=f"{a} is strictly more specific than {b}"
        elif sets[b]<sets[a]: term=f"{b} is strictly more specific than {a}"
        else: term=f"{a} and {b} are incomparable"
        assert term in explanation,term
        expected.append(term)
    print("10 independent head comparisons over nine ground pairs:",json.dumps(expected))
    branches=[]
    for line in explanation.splitlines():
        if not line.strip().startswith("python3 "): continue
        argv=shlex.split(line)
        assert argv[:3]==["python3","trail.py","solve"]
        candidate=argv[-1].split("=")[-1]
        r=json.loads(cli(*argv[2:],code=(1 if candidate=="right" else 0)))
        if candidate!="right":
            write(cert,r)
            result=json.loads(cli("replay",src,cert))["dictionary"]
        else:
            result=r["tree"]["children"][0]["status"]
        branches.append((candidate,result))
    assert sorted(branches)==[("diagonal","diagonal(works)"),("general","general"),("left","left"),("right","missing"),("twin","twin")]
    print("5 generated commands replayed with a space in the input filename:",branches)
    write(src,{"goal":"K(Byte)","instances":[rule("wrap","K(?a)","K(?a)","Leaf(?a)"),rule("end","K(Byte)"),rule("leaf","Leaf(Byte)")]})
    flags=["--select","root=wrap","--select","root.0=wrap","--select","root.0.0=end"]
    proof=json.loads(cli("solve",src,*flags))
    write(cert,proof)
    r=json.loads(cli("replay",src,cert))
    assert r["nodes"]==5 and r["dictionary"]=="wrap(wrap(end,leaf),leaf)"
    assert "Verified complete dictionary: wrap(wrap(end,leaf),leaf)" in cli("explain",src,"--proof",cert,"--at","root.0.0")
    print("nested finite proof:",r)
    for budget,reason in [(["--depth","1"],"depth_limit"),(["--nodes","2"],"node_limit")]:
        limited=json.loads(cli("solve",src,*flags,*budget,code=1))
        assert limited["deferred_choices"]["root.0.0"]==reason
        print("bounded branch:",budget,limited["deferred_choices"])
    proof["tree"]["children"][1]["instance"]="end"
    write(cert,proof)
    assert "root.1" in cli("explain",src,"--proof",cert,"--at","root.0.0",code=2)
    print("off-path corruption rejected at root.1 during root.0.0 explanation")
if __name__=="__main__":
    with TemporaryDirectory() as d:
        run(Path(d))
