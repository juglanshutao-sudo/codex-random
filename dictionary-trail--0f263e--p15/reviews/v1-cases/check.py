"""Independent bounded CLI probes; writes generated profiles only in a temp directory."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
def rule(name, head, *req):
    return {"id": name, "head": head, "requires": list(req)}
def put(file, obj):
    file.write_text(json.dumps(obj))
def call(*args):
    proc = subprocess.run([sys.executable, "-B", str(ROOT/"trail.py"), *map(str,args)], capture_output=True, text=True)
    return proc.returncode, json.loads(proc.stdout or proc.stderr)

def run(d):
    source, guide, cert = [d/(n+".json") for n in ("source","guide","cert")]
    rows = []
    def prove(problem, choices=None):
        put(source, problem)
        if choices is None: return call("solve", source)
        put(guide, choices)
        return call("solve",source,"--choices",guide)
    def replay(proof):
        put(cert, proof)
        return call("replay",source,cert)
    def row(case, expected, actual):
        assert actual == expected, (case,expected,actual)
        rows.append({"case":case,"observed":actual})
    rel = [rule("common","Rel(?x,?x)","Print(?x)"),
           rule("rightB","Rel(?x,B)","Paint(?x)"),rule("pB","Print(B)")]
    for goal, expected in [("Rel(A,A)","unsatisfied"),("Rel(B,B)","ambiguous"),("Rel(B,A)","missing"),("Rel(A,B)","unsatisfied")]:
        code, res=prove({"goal":goal,"instances":rel})
        row(goal, [1,expected], [code,res["tree"]["status"]])
    ambiguous = {"goal":"Rel(B,B)","instances":rel}
    code,w = prove(ambiguous,{"root":"common"})
    row("overlap with proved prerequisite",[0,"common(pB)"],[code,replay(w)[1]["dictionary"]])
    code,w = prove(ambiguous,{"root":"rightB"})
    row("matching but failing prerequisite",[1,"Paint(B)","missing"],[code,w["tree"]["children"][0]["goal"],w["tree"]["children"][0]["status"]])
    code,w = prove({"goal":"Rel(?a,B)","instances":rel})
    row("non-ground input",2,code)
    code,w = prove({"goal":"Rel(B,B)","instances":[rule("leak","Rel(?x,?y)","Paint(?z)")]})
    row("unbound prerequisite",2,code)
    program = {"goal":"Cook(Box(A),Box(B))","instances":[
        rule("cook","Cook(Box(?a),Box(?b))","Heat(?b)","Heat(?a)","Heat(?b)"),
        rule("a","Heat(A)"),rule("b","Heat(B)")]}
    code, proof = prove(program)
    row("substitution flips arguments; repeated sibling", [0,"cook(b,a,b)"], [code,replay(proof)[1]["dictionary"]])
    for title, action in [
        ("reorder prerequisite children",lambda t:t["children"].reverse()),
        ("omit prerequisite",lambda t:t["children"].pop()),
        ("silently change substitutions",lambda t:t["bindings"].update({"?a":"B","?b":"A"})),
        ("fabricate head candidates",lambda t:t["matches"].append("missing")),
        ("graft sibling goal",lambda t:t["children"][0].update({"goal":"Heat(A)","instance":"a"})),
    ]:
        forged=deepcopy(proof); action(forged["tree"])
        row(title,2,replay(forged)[0])
    code,w=call("solve",source,"--nodes","3")
    row("insufficient global node budget",[1,"node_limit",2],[code,w["tree"]["status"],w["tree"]["pending"]])
    recursive={"goal":"Keep(Int)","instances":[rule("wrap","Keep(?t)","Keep(?t)"),rule("end","Keep(Int)")]}
    code,w=prove(recursive,{"root":"wrap"})
    rows.append({"case":"recursive overlap with no child choice","exit":code,"observed":w.get("tree",{}).get("children",[])})
    code,w=prove(recursive,{"root":"wrap","root.0":"end"})
    if code==0:
        actual = replay(w)[1]
    else:
        actual = w
    rows.append({"case":"finite path-specific proof wrap(end)","exit":code,"observed":actual})
    return rows

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        print(json.dumps(run(Path(directory)),ensure_ascii=False,indent=2))
