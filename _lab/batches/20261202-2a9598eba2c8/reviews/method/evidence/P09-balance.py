"""Independent manufactured pressure/flow model, reversed edge convention, disconnected diagnostics."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def run(root,name,model,code):
    path=root/(name+".json");dest=root/(name+".output.json")
    path.write_text(json.dumps(model))
    r=subprocess.run([sys.executable,"loop_head.py",str(path),"--json",str(dest)],capture_output=True,text=True)
    print(name,"exit",r.returncode);assert r.returncode==code,r.stderr
    return json.loads(dest.read_text())

heads={"R":80,"A":70,"B":45,"D":20,"T":45}
links=[("R","A",4),("R","B",2),("A","B",1),("D","A",-3),("B","D",2),("T","A",-1),("T","D",2),("B","T",0)]
net=dict.fromkeys(heads,0)
edges=[]
for i,(a,b,q) in enumerate(links):
    r=abs(heads[a]-heads[b])/(q*q) if q else 4
    net[a]-=q;net[b]+=q
    edges.append({"id":str(i),"from":a,"to":b,"r":r})
base=[{"id":k,**({"head":h} if k in ("R","D") else {"demand":net[k]})} for k,h in heads.items()]
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for reverse,offset in [(False,0),(True,830)]:
        nodes=[{**n,"head":n["head"]+offset} if "head" in n else n for n in base]
        pipes=[{**e,"from":e["to"],"to":e["from"]} if reverse else e for e in edges]
        out=run(root,"reversed" if reverse else "initial",dict(nodes=nodes,edges=pipes),0)
        part=out["components"][0]
        measured={n["id"]:n["head_m"] for n in part["nodes"]}
        flow={e["id"]:e["flow_L_s"] for e in part["edges"]}
        net2=dict.fromkeys(heads,0.)
        err=0
        for i,e in enumerate(pipes):
            a,b,q=e["from"],e["to"],flow[e["id"]]
            net2[a]-=q;net2[b]+=q
            err=max(err,abs(measured[a]-measured[b]-e["r"]*q*abs(q)))
            assert abs(q-links[i][2]*(-1 if reverse else 1)) < 1e-7
        mass=max(abs(net2[k]-net[k]) for k in net2)
        assert err<1e-8 and mass<1e-8 and len(part["loops"])==4
        assert max(abs(heads[k]+offset-h) for k,h in measured.items())<1e-8
        print("edges",len(flow),"independent law residual",err,"max net imbalance",mass,"cycle count",len(part["loops"]))
    islands={"nodes":[{"id":"a","demand":.3},{"id":"b","demand":-.1},{"id":"c","demand":-.2},{"id":"d","demand":.000001}],"edges":[{"id":"x","from":"a","to":"b","r":1},{"id":"y","from":"b","to":"c","r":2}]}
    p=run(root,"floating",islands,2)["components"]
    assert [c["status"] for c in p]==["relative","infeasible"]
    print([(c["members"],c["status"]) for c in p])
