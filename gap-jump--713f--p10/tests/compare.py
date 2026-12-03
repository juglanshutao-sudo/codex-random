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

# Walk all histories of the published ending; send one witness per distinct state.
from oracle import value
source=json.loads((ROOT/'demo'/'study-source.json').read_text())
positions={}
def walk(board,side,h):
    if (board,side) in positions: return
    result=value(board,side)
    positions[(board,side)]=[h,side if result[0] else 3-side,result[1]]
    for m in legal(board,side):walk(after(board,side,m),3-side,h+[m])
walk(tuple(source['board']),1,[])
js="""const K=require('./engine.js');const origin=K.base(6,'short-stop'),cache=new Map();
const cases=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const [path,winner,plies] of cases){const s=path.reduce(K.play,origin),v=K.solveStudy(s,cache);
if(v.winner!==winner||v.plies!==plies)throw Error(JSON.stringify([path,winner,plies,v]));}
console.log(cases.length,'distinct reachable study states: exhaustive winner and distance match independent Python minimax');"""
subprocess.run(['node','-e',js],cwd=ROOT,input=json.dumps(list(positions.values())),text=True,check=True)
