"""Run from a frozen P14 directory. Requires only stdlib and P14's CLI."""
from itertools import combinations
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
from time import perf_counter

def run(script, args, data=None):
    return subprocess.run([sys.executable,"-B",script,*map(str,args)],input=data,text=True,capture_output=True)

def subsets_hole(g):
    vertices = g["vertices"]
    edge = {frozenset(pair) for pair in g["edges"]}
    for k in range(4,len(vertices)+1):
        for subset in combinations(vertices,k):
            neighbor = {v: {w for w in subset if frozenset((w,v)) in edge} for v in subset}
            if all(len(ns)==2 for ns in neighbor.values()):
                reached = set()
                queue = [subset[0]]
                while queue:
                    v = queue.pop()
                    if v not in reached:
                        reached.add(v)
                        queue.extend(neighbor[v])
                if len(reached)==k:
                    return True
    return False

def check_hole(g, seq):
    vertices = set(seq)
    induced = {frozenset(e) for e in g["edges"] if set(e)<=vertices}
    cycle = {frozenset((v, seq[i-1])) for i,v in enumerate(seq)}
    assert len(seq)>=4 and len(vertices)==len(seq) and induced==cycle

def graph(n, edges):
    names = [f"点 {i}" for i in range(n)]
    return {"vertices":names,"edges":[[names[a], names[b]] for a,b in edges]}

def exercise(g, folder, expect):
    text = json.dumps(g)
    tmp = folder/"graph.json"
    tmp.write_text(text)
    solved = run("atlas.py",["solve","-"],text)
    assert solved.returncode==0,solved.stderr
    proof = json.loads(solved.stdout)
    assert proof["chordal"]==expect
    checked = run("verify.py",[tmp,"-"],solved.stdout)
    assert checked.returncode==0,checked.stderr
    for entry in proof["components"]:
        if entry["kind"]=="hole":
            check_hole(g,entry["vertices"])
    return proof

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    rng=random.Random(47229)
    counts={True:0,False:0}
    for n in (7,8,9):
        for p in (.12,.35,.60,.88):
            for _ in range(4):
                g=graph(n,[ab for ab in combinations(range(n),2) if rng.random()<p])
                expected=not subsets_hole(g)
                exercise(g,folder,expected)
                counts[expected]+=1
    print("48 seeded graphs via solve/verify; independent induced-subset oracle",counts)
    # Wheel's hub can supply an ordinary 22-cycle through part of the rim, but
    # the hub contributes forbidden chords. Include positive and isolated components.
    ring=23
    g=graph(29,[(i,(i+1)%ring) for i in range(ring)] + [(i,ring) for i in range(ring)] +
            [(24,25),(24,26),(25,26),(25,27),(26,27)])
    proof=exercise(g,folder,False)
    hole=next(e for e in proof["components"] if e["kind"]=="hole")
    assert len(hole["vertices"])==ring
    file=folder/"graph.json"
    hole["vertices"].reverse()
    proof["components"].reverse()
    assert run("verify.py",[file,"-"],json.dumps(proof)).returncode==0
    hole["vertices"]=g["vertices"][:5]+[g["vertices"][ring]]
    forged=run("verify.py",[file,"-"],json.dumps(proof))
    assert forged.returncode==2
    print("23-rim wheel with a diamond and an isolate: reverse cycle accepted; chorded forged cycle rejected")
    print(forged.stderr.strip())
    for n in (128,256,512):
        g=graph(n,combinations(range(n),2))
        file.write_text(json.dumps(g))
        proof=run("atlas.py",["solve",file])
        start=perf_counter()
        checked=run("verify.py",[file,"-"],proof.stdout)
        duration=perf_counter()-start
        explanation=run("atlas.py",["explain",file])
        assert proof.returncode==checked.returncode==explanation.returncode==0
        print(f"K{n}: proof {len(proof.stdout.encode())} bytes; explain {len(explanation.stdout.encode())} bytes; verify CLI {duration:.3f}s")
