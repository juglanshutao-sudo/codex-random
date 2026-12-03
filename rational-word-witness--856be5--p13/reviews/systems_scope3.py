"""Independent projection-package workflow and mutation probes, /root/systems_panel."""
import json
from pathlib import Path
from itertools import product
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]


def run(*args):
    p=subprocess.run([sys.executable,"-B",str(root/"rww.py"),*map(str,args)],capture_output=True)
    return p.returncode,json.loads(p.stdout)


with tempfile.TemporaryDirectory() as dd:
    d=Path(dd);src=d/"source.json";artifact=d/"package.json";compact=d/"compact.json"
    left={"initial":[1,0,0,0],"final":[0,0,1,0],"transitions":{
        "pay":[[1,1,"-2/3",0],[0,1,0,0],[0,0,1,0],[0,0,2,0]],
        "hold":[[1,0,0,0],[0,1,0,0],[0,0,"1/2",0],[0,0,1,0]]}}
    right={"initial":[0],"final":[1],"transitions":{"pay":[[4]],"hold":[[1]]}}
    src.write_text(json.dumps({"alphabet":["pay","hold"],"left":left,"right":right}))
    rc,pkg=run("trim",src)
    artifact.write_text(json.dumps(pkg));assert rc==0
    assert pkg["states"]["left"]==dict(kept=[0,2],unreachable=[3],reachable_without_final=[1])
    assert pkg["states"]["right"]["kept"]==[]
    print("source partitions",pkg["states"],"verified",run("verify-trim",src,artifact))
    rc,m=run("trim",src,"--model-only");compact.write_text(json.dumps(m))
    assert m==pkg["model"] and rc==0
    for k in range(3):
        for w in product(["pay","hold"],repeat=k):
            term=json.dumps(w)
            before,after=[run("evaluate",p,term)[1] for p in (src,compact)]
            assert all(before[t]==after[t] for t in ["left_value","right_value","difference"])
    print("model-only evaluation invariant",7,"words;",run("compare",compact)[1]["word"])
    pkg["states"]["left"]["kept"]=[0,1];artifact.write_text(json.dumps(pkg))
    print("bad map",run("verify-trim",src,artifact))
    assert run("verify-trim",src,artifact)[0]==2
    pkg["states"]["left"]["kept"]=[0,2];pkg["model"]["left"]["final"][0]="2"
    artifact.write_text(json.dumps(pkg))
    print("modified rational coefficient",run("verify-trim",src,artifact))
    assert run("verify-trim",src,artifact)[0]==2
