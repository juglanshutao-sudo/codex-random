"""Independent P15 review oracle, seed 31907. Exhaustive small cyclic graphs."""
import sys, random, subprocess, json
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from tally import decode
rng=random.Random(31907)
def oracle(m,word):
    o=("0",0)
    t=("sink",len(word)+1)
    nodes=[(s,pos) for s in ["0","1","2"] for pos in range(len(word)+1)]+[t]
    inf=float("inf")
    d={(a,b): 0 if a==b else inf for a in nodes for b in nodes}
    arcs=[]
    for s,pos in nodes[:-1]:
        if pos==len(word) and s in m['final']: arcs.append(((s,pos),t,F(m['final'][s]),""))
        for a in m["arcs"]:
            if s==a["src"] and word.startswith(a["read"],pos):
                arcs.append(((s,pos),(a["dst"],pos+len(a["read"])),F(a["cost"]),a["write"]))
    for a,b,w,txt in arcs: d[a,b]=min(d[a,b],w)
    for k in nodes:
        for a in nodes:
            for b in nodes: d[a,b]=min(d[a,b],d[a,k]+d[k,b])
    opt=d[o,t]
    if opt==inf: return None
    edges=[e for e in arcs if d[o,e[0]]+e[2]+d[e[1],t]==opt]
    circ=[e for e in edges if e[2]+d[e[1],e[0]]==0]
    results=[]
    def walk(a,seen,word):
        if a==t: results.append(word)
        for s,b,_,text in edges:
            if a==s and b not in seen: walk(b,seen|{b},word+text)
    walk(o,{o},"")
    return opt, "infinite" if circ else ("multiple" if len(results)>1 else "one"), "infinite" if any(e[3] for e in circ) else ("multiple" if len(set(results))>1 else "one")
for i in range(400):
    m={'start':'0','final':{s:rng.choice([0,'0.000000001','0.1']) for s in ['0','1','2'] if rng.random()<.7},'arcs':[]}
    for j in range(rng.randrange(1,14)):
        a=dict(id=str(j),src=str(rng.randrange(3)),dst=str(rng.randrange(3)),read=rng.choice(['','','a']),write=rng.choice(['','','A','aa']),cost=rng.choice([0,0,'0.1','0.000000001']))
        m['arcs'].append(a)
    w=rng.choice(['','a','aa'])
    v=decode(m,w)
    tested=None if v['status']=='no_match' else (F(v['cost']),v['paths'],v['outputs'])
    assert oracle(m,w)==tested,(m,w,v)
print("400 cyclic epsilon transducers matched independent Fraction/Floyd-Warshall oracle")
