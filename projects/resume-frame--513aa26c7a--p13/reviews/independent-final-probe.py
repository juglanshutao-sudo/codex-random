import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def cmd(*args):
    return subprocess.run([sys.executable,"-B","resume_frame.py",*map(str,args)],text=True,capture_output=True)

def I(n): return {"int":n}
def V(x): return {"var":x}
def add(x,y): return {"add":[x,y]}
def perform(x,n): return {"perform":[x,I(n)]}
def resume(x,n): return {"resume":[x,I(n)]}
def handler(x,delta,ops):
    return {"handle":{"body":x,"return":["ret",add(V("ret"),I(delta))],"ops":ops}}

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    s,a=d/"main.json", d/"exec.json"
    inn=handler(add(perform("inner",7),perform("outer",2)),2,{"inner":["p","k",add(resume("k",8),I(20))]})
    for label,clause,answer in [("continue",resume("k",3),48),("abort",I(73),73)]:
        body=handler(handler(inn,5,{}),10,{"outer":["p","k",clause]})
        s.write_text(json.dumps(body))
        run=cmd("run",s,"--export",a)
        assert run.returncode==0 and json.loads(run.stdout)["value"]==answer
        def inspect(*flags):
            cp=cmd("inspect",a,"--json",*flags)
            assert cp.returncode==0,cp.stderr
            return json.loads(cp.stdout)
        complete=inspect()
        print(label,"final",complete)
        states=[x["state"] for x in complete["handles"]]
        assert states==(["returned","returned"] if label=="continue" else ["exited-without-return","never-resumed"])
        events=json.loads(a.read_text())["result"]["trace"]
        k2=complete["handles"][1]
        expected=["/handle/body/handle/body","/handle/body"]
        assert [f["path"] for f in k2["capture"]["forwarded_through"]]==expected and k2["capture"]["handler"]["path"]==""
        for boundary in range(len(events)+1):
            rep=inspect("--at",boundary)
            assert rep["through"]==boundary and "outcome" not in rep
            for row in rep["handles"]:
                relevant=[e["event"] for e in events[:boundary] if e.get("handle")==row["handle"]]
                state={"perform":"captured","resume":"resumed","resume-return":"returned"}[relevant[-1]]
                assert row["state"]==state
        assert cmd("inspect",a,"--at",0,"--handle",1).returncode==2
        assert cmd("inspect",a,"--at",len(events)+1).returncode==2
        doc=json.loads(a.read_text())
        doc["result"]["trace"][0]["captured"]=[]
        a.write_text(json.dumps(doc))
        cp=cmd("inspect",a,"--json")
        assert cp.returncode==2 and not cp.stdout
        print("prefixes",len(events)+1,"verified; unknown handle / out-of-range / altered frames rejected")
    old=cmd("inspect","evidence/v1/forward.run.json","--json")
    assert old.returncode==0 and json.loads(old.stdout)["outcome"]=={"value":107}
    print("V1 archive ->",json.loads(old.stdout)["outcome"])

