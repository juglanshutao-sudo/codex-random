import collections
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def cmd(*args):
    return subprocess.run([sys.executable,"-B","branch_reply.py",*map(str,args)],text=True,capture_output=True)

def load(path):
    return json.loads(Path(path).read_text())

def evaluate(model,nodes,idx,s):
    node=nodes[idx]; op=node["op"]
    if op in ("and","or"):
        terms=[evaluate(model,nodes,child,s) for child in node["args"]]
        return (all if op=="and" else any)(terms)
    successors=[v for u,a,v in model["transitions"] if u==s and a==node["action"]]
    terms=[evaluate(model,nodes,node["arg"],end) for end in successors]
    return (all if op=="box" else any)(terms)

def finite_trace_equal(a,b):
    def nexts(graph,group,lab):
        return frozenset(y for x,z,y in graph["transitions"] if x in group and z==lab)
    alphabet={z for g in (a,b) for _,z,_ in g["transitions"]}
    queue=collections.deque([(frozenset([a["initial"]]),frozenset([b["initial"]]))]); seen=set(queue)
    while queue:
        x,y=queue.popleft()
        assert bool(x)==bool(y)
        for act in alphabet:
            nxt=(nexts(a,x,act),nexts(b,y,act))
            if nxt not in seen:
                queue.append(nxt); seen.add(nxt)
    return len(seen)

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    proto=Path("examples/protocol")
    spec=proto/"spec.json"
    f=d/"old-property.json"
    for name,eq,prop in [("before",False,False),("partial",False,True),("after",True,True)]:
        graph=proto/(name+".json")
        cert=d/(name+".cert.json")
        assert cmd("compare",spec,graph,"-o",cert).returncode==0 and cmd("check",spec,graph,cert).returncode==0
        verdict=load(cert); assert verdict["equivalent"]==eq
        if name=="before":
            assert cmd("formula",spec,graph,cert,"-o",f).returncode==0
            for choice in [1,2]:
                walk=cmd("walk",spec,graph,cert,"--choose",choice)
                assert walk.returncode==0 and "没有同标号" in walk.stdout
        full=json.loads(cmd("holds",graph,f,"--states").stdout)
        assert full["holds"]==prop
        selected=json.loads(cmd("holds",graph,f,"--subformula",3,"--states").stdout)
        pairs=finite_trace_equal(load(spec),load(graph))
        print(name,"trace-product",pairs,"proof",eq,"root property",prop,"subformula3",selected["satisfying_states"])

    # Every left response has an exact twin on the right. A fourth right response
    # can do all three labels, whereas every left successor lacks a different one.
    labels=["commit","cancel","retry"]
    def mk(extra):
        states=["i","done","o0","o1","o2"]+(["wide"] if extra else [])
        edges=[["i","begin",s] for s in states[2:]]
        for idx,s in enumerate(states[2:]):
            edges.extend([s,lab,"done"] for n,lab in enumerate(labels) if idx!=n)
        return dict(states=states,initial="i",transitions=edges)
    left,right=d/"left",d/"right"; left.write_text(json.dumps(mk(False))); right.write_text(json.dumps(mk(True)))
    cert=d/"cert"; hml=Path("reviews/independent-final-hml.json")
    assert cmd("compare",left,right,"-o",cert).returncode==0
    assert load(cert)["nodes"][0]["side"]=="right" and len(load(cert)["nodes"][0]["responses"])==3
    assert cmd("formula",left,right,cert,"-o",hml).returncode==0
    F=load(hml); nodes=F["nodes"]; root=F["root"]
    assert nodes[root]["op"]=="box" and nodes[nodes[root]["arg"]]["op"]=="or"
    print("3-way right attack ->",nodes[root],"body",nodes[nodes[root]["arg"]],"full formula",F)
    count=0
    for path,truth in [(left,True),(right,False)]:
        model=load(path)
        for j in range(len(nodes)):
            actual=json.loads(cmd("holds",path,hml,"--subformula",j,"--states").stdout)
            expected={s for s in model["states"] if evaluate(model,nodes,j,s)}
            assert set(actual["satisfying_states"])==expected and actual["holds"]==(model["initial"] in expected)
            assert j!=root or ("done" in expected and actual["holds"]==truth)
            count+=len(model["states"])
        print(path.name,"root set",sorted(expected))
    print("all node/state comparisons",count)
    # This property alone can hold even though a missing unrelated 'audit' edge distinguishes the graphs.
    third=mk(False); third["transitions"].append(["i","audit","done"]); model=d/"third"; model.write_text(json.dumps(third))
    assert json.loads(cmd("holds",model,hml).stdout)["holds"] is True
    assert json.loads(cmd("compare",left,model).stdout)["equivalent"] is False
    F["nodes"][root]["arg"]=root
    invalid=d/"cycle.json"; invalid.write_text(json.dumps(F))
    failed=cmd("holds",left,invalid)
    assert failed.returncode==2
    print("unrelated audit -> property true, compare false; cyclic formula",failed.returncode,failed.stderr.strip())

