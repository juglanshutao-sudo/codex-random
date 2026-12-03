import json,subprocess
from oracle import ROOT, fresh, legal, after, Random
rng=Random(713)
requests=[]
for size in [4,6,8]:
    for game in range(12):
        b=fresh(size);side=1;history=[]
        while True:
            choices=legal(b,side)
            requests.append([size,history.copy(),b,choices])
            if not choices: break
            m=rng.choice(choices);history.append(m);b=after(b,side,m);side=3-side
js="""const K=require('./engine.js');let q=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(let [n,h,b,expected] of q){let s=h.reduce(K.play,K.start(n));
let a=K.legal(s).sort((x,y)=>x[0]-y[0]||x[1]-y[1]);
if(JSON.stringify(s.cells)!==JSON.stringify(b)||JSON.stringify(a)!==JSON.stringify(expected))throw Error(JSON.stringify([n,h]));}
console.log(q.length,'reachable positions matched across 36 complete deterministic sample games');"""
subprocess.run(['node','-e',js],cwd=ROOT,input=json.dumps(requests),text=True,check=True)
