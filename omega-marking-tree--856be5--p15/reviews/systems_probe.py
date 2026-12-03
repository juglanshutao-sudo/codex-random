"""Independent Petri-net CLI probes by /root/systems_panel. Optional project-root argument."""
from collections import deque
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]


def invoke(name,*args):
    return subprocess.run([sys.executable,"-B",str(root/name),*map(str,args)],capture_output=True)


def step(move,a,b):
    return {"name":move,"pre":a,"post":b}


with tempfile.TemporaryDirectory() as directory:
    d=Path(directory)
    model,proof=d/"net.json",d/"tree.json"
    moves=[step("forward",[2,0,0],[0,1,1]),step("back",[0,1,1],[2,0,0]),step("shift",[0,1,0],[0,0,1])]
    targets=list(product(range(4),repeat=3))
    start=(3,0,0)
    reachable={start}
    queue=deque([start])
    while queue:
        current=queue.popleft()
        for transition in moves:
            candidate=tuple(i-j+k for i,j,k in zip(current,transition["pre"],transition["post"]))
            if all(i>=j for i,j in zip(current,transition["pre"])) and candidate not in reachable:
                reachable.add(candidate)
                queue.append(candidate)
    net={"places":["p","q","r"],"initial":start,"transitions":moves,"targets":targets}
    model.write_text(json.dumps(net))
    ret=invoke("omega.py",model,"--export",proof)
    cert=json.loads(proof.read_text())
    statuses=[any(all(p>=q for p,q in zip(state,target)) for state in reachable) for target in targets]
    assert statuses==[q["status"]=="covered" for q in cert["queries"]]
    print("exact reachability oracle",sorted(reachable),len(targets),"targets",sum(statuses),"covered",ret.returncode)
    print("certificate re-open",invoke("check.py",model,proof).stdout.decode().strip().replace("\n"," "))
    corrupted=json.loads(proof.read_text());corrupted["nodes"][0]["missing"]=["forward"]
    proof.write_text(json.dumps(corrupted))
    bad=invoke("check.py",model,proof)
    print("incorrect open branch",bad.returncode,bad.stderr.decode().strip())
    net={"places":["left","right"],"initial":[1,0],"transitions":[step("send",[1,0],[0,1])],"targets":[[0,1],[9,9]]}
    model.write_text(json.dumps(net))
    ret=invoke("omega.py",model,"--nodes","1","--witness-states","2","--export",proof,"--json")
    cert=json.loads(ret.stdout)
    print("one enabled firing, budget 1 symbolic / 2 concrete",[(q["status"],q["witness"]) for q in cert["queries"]],invoke("check.py",model,proof).returncode)
    before=model.read_bytes()
    refused=invoke("omega.py",model,"--export",model)
    print("model as export",refused.returncode,"preserved",model.read_bytes()==before)
    net["transitions"][0]["pre"]=[False,0]
    model.write_text(json.dumps(net))
    err=invoke("omega.py",model)
    print("boolean arc",err.returncode,err.stderr.decode().strip())
