"""Black-box certificates, exact JSON labels and a brute-force relation oracle."""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,"-B","branch_reply.py",*map(str,args)],capture_output=True,text=True)

def model(states,initial,edges):
    return dict(states=states,initial=initial,transitions=edges)

def brute(L,R):
    # Enumerate EVERY relation that contains the initial pair. Maximum 2^8 candidates here.
    allpairs=list(itertools.product(L["states"],R["states"]))
    init=(L["initial"],R["initial"])
    others=[p for p in allpairs if p!=init]
    for bits in range(1<<len(others)):
        rel={init}|{p for i,p in enumerate(others) if bits>>i&1}
        def defend(u,v,forward):
            le,re=(L,R) if forward else (R,L)
            for src,a,x in le["transitions"]:
                if src==u and not any(s==v and b==a and ((x,y) if forward else (y,x)) in rel
                                       for s,b,y in re["transitions"]):
                    return False
            return True
        if all(defend(x,y,True) and defend(y,x,False) for x,y in rel):
            return True
    return False

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    left,right,cert=d/"L.json",d/"R.json",d/"proof.json"
    def get(L,R):
        left.write_text(json.dumps(L))
        right.write_text(json.dumps(R))
        cp=cli("compare",left,right,"-o",cert)
        assert cp.returncode==0,cp.stderr
        ck=cli("check",left,right,cert)
        assert ck.returncode==0,ck.stderr
        return json.loads(cert.read_text())
    def damaged(name,mod):
        cp=d/"modified.json"
        cp.write_text(json.dumps(mod))
        got=cli("check",left,right,cp)
        print(name,got.returncode,got.stderr.strip())
        assert got.returncode==2
    # The five-step common loop-free prelude moves the branching obligation into rank 7.
    names=list(range(9))
    common=[[i,"start",i+1] for i in range(5)]
    L=model(names,0,common+[[5,{"界":[True,1]},6],[6,"x",8],[6,"y",8],[6,"z",8]])
    R=model(list(range(11)),0,common+[[5,{"界":[True,1]},j] for j in [6,7,8]]+
            [[6,"x",9],[7,"y",9],[8,"z",9]])
    proof=get(L,R)
    assert not proof["equivalent"] and proof["nodes"][0]["round"]==7
    print("prefixed choice: root rank",proof["nodes"][0]["round"],"DAG nodes",len(proof["nodes"]))
    for choice in [1,2,3]:
        got=cli("walk",left,right,cert,"--choose",*(["1"]*5+[str(choice)]))
        assert got.returncode==0 and "没有同标号" in got.stdout
        print("choice",choice,got.stdout.strip().splitlines()[-3:])
    fork=next(i for i,n in enumerate(proof["nodes"]) if len(n["responses"])==3)
    mod=copy.deepcopy(proof)
    mod["nodes"][fork]["responses"].pop(1)
    damaged("missing middle reply",mod)
    mod=copy.deepcopy(proof)
    mod["nodes"][0]["round"]+=2
    damaged("false root rank",mod)
    swapped=get(R,L)
    assert not swapped["equivalent"] and swapped["nodes"][0]["round"]==7
    # Distinct JSON identifiers true and 1 and reordered object keys; matching split loop clones.
    L=model([True,1,"dead"],True,[[True,{"x":[2,False],"q":" τ "},1],[1,"tick",1]])
    R=model(["a","b","c","isolated"],"a",[
        ["a",{"q":" τ ","x":[2.0,False]},"b"],["a",{"q":" τ ","x":[2,False]},"c"],
        ["a",{"q":" τ ","x":[2,False]},"c"],["b","tick","b"],["c","tick","c"]])
    pos=get(L,R)
    assert pos["equivalent"] and sorted(pos["relation"])==[[0,0],[1,1],[1,2],[2,3]]
    root=cli("walk",left,right,cert)
    assert root.returncode==0 and '"b"' in root.stdout and '"c"' in root.stdout
    print("cyclic positive incl unreachable",pos["relation"],"walk",root.stdout.strip().splitlines()[2:])
    mod=copy.deepcopy(pos)
    mod["relation"].remove([2,3])
    damaged("missing unreachable but equivalent pair",mod)
    R["transitions"][0][1]["q"]="τ"
    n=get(L,R)
    assert not n["equivalent"] and n["nodes"][0]["round"]==1
    print("space-preserving action perturbation ->",n["equivalent"],"root rank",n["nodes"][0]["round"])
    rng=random.Random(69163)
    counts=[0,0]
    for i in range(42):
        def random_model():
            ns=list(range(3))
            return model(ns,0,[[a,lab,b] for a in ns for lab in ("x","y") for b in ns if rng.random()<0.16])
        a=random_model()
        b=a if i%6==0 else random_model()
        expected=brute(a,b)
        actual=get(a,b)["equivalent"]
        assert actual==expected,(i,a,b,expected)
        counts[int(actual)]+=1
    print("3x3-state seed 69163: 42 pairs, false/true",counts,"CLI/complete relation search mismatches 0")
