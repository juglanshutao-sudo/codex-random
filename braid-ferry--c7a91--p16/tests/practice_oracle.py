"""Cross-check production practice acceptance against an independent bounded BFS."""
from collections import Counter, deque
from itertools import product
import json
from pathlib import Path
import random
import subprocess
root=Path(__file__).resolve().parents[1]
letters=(1,2,3,-1,-2,-3)
templates={}
def add(a,b):
    templates.setdefault(tuple(a),[]).append(tuple(b))
for i in range(1,4):
    for sign in (1,-1):
        a=i*sign;add((a,-a),())
for a,b in product((1,-1),(3,-3)):
    add((a,b),(b,a));add((b,a),(a,b))
for sign in (1,-1):
    for a,b in ((1,2),(2,3),(2,1),(3,2)):
        u,v=a*sign,b*sign
        add((u,v,u),(v,u,v))

def distances(start,budget,maximum,insert):
    q=deque([start]);depth={start:0}
    while q:
        w=q.popleft()
        if depth[w]>=budget:continue
        children=[]
        for i in range(len(w)+1):
            for width in (2,3):
                if i+width<=len(w):
                    children.extend(w[:i]+new+w[i+width:] for new in templates.get(w[i:i+width],()))
            if insert and len(w)+2<=maximum:
                children.extend(w[:i]+(g,-g)+w[i:] for g in letters)
        for c in children:
            if c not in depth:
                depth[c]=depth[w]+1;q.append(c)
    return depth
rng=random.Random(713)
cases=[]
for _ in range(100):
    size=rng.randrange(4)
    start=tuple(rng.choice(letters) for _ in range(size))
    budget=rng.randrange(1,5);insert=bool(rng.randrange(2));maximum=4
    tree=distances(start,budget,maximum,insert)
    possible=sorted(set(tree)-{start})
    arbitrary=tuple(rng.choice(letters) for _ in range(rng.randrange(5)))
    for target in ([rng.choice(possible)] if possible else [])+[arbitrary]:
        expected=tree.get(target) if target!=start else None
        cases.append({"spec":{"start":start,"target":target,"max":maximum,"budget":budget,"insert":insert},"expected":expected})
script="""
import fs from 'node:fs';
import {createPractice,makeCert,solve,verifyCert} from './src/engine.mjs';
const requests=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(requests.map(({spec})=>{
  try{
    const l=createPractice(spec),cert=makeCert(l,solve(l).path);
    verifyCert([],JSON.parse(JSON.stringify(cert)));
    return l.par;
  }catch(e){return null;}
})));
"""
answers=json.loads(subprocess.run(["node","--input-type=module","-e",script],cwd=root,input=json.dumps(cases),text=True,capture_output=True,check=True).stdout)
for case,answer in zip(cases,answers,strict=True):
    assert case["expected"]==answer, (case,answer)
print(json.dumps({"seed":713,"independent":"Python template substitution and deque BFS","queries":len(cases),"accepted":sum(a is not None for a in answers),"rejected":sum(a is None for a in answers),"shortestLengths":dict(Counter(a for a in answers if a is not None)),"cases":[{**case,"actual":actual} for case,actual in zip(cases,answers)]},separators=(',',':')))
