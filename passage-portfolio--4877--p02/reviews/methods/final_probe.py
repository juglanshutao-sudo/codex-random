from pathlib import Path
from fractions import Fraction as F
import csv,itertools,json,math,statistics,subprocess
n=Path.cwd().name[-2:]
def rows(path): return list(csv.DictReader(Path(path).open()))
def rerun(path):
    r=subprocess.run(['python3','-B','plan.py',path,'--curve','--verify'],capture_output=True,text=True,check=True)
    return json.loads(r.stdout)
for path in ('evidence/witness.json','examples/fork.json','examples/paired-directions.json'):
    data=json.loads(Path(path).read_text()); result=rerun(path)
    edges=data['barriers']; budget=data['budget']; values=[F(0)]*(budget+1)
    for mask in range(2**len(edges)):
        cost=sum(e['cost'] for j,e in enumerate(edges) if mask>>j&1)
        if cost>budget: continue
        # Ordered pairs accumulated by walking away from each possible start.
        w=data['reaches'];ad={i:[] for i in w}
        for j,e in enumerate(edges):
            i,k=e['a'],e['b']; p=F(1) if mask>>j&1 else F(str(e['passage']))
            ad[i].append((k,p));ad[k].append((i,p))
        total=F(0)
        for start in w:
            todo=[(start,None,F(1))]
            while todo:
                u,prev,p=todo.pop()
                total+=w[start]*w[u]*p
                todo.extend((v,u,p*factor) for v,factor in ad[u] if v!=prev)
        values[cost]=max(values[cost],100*total/sum(w.values())**2)
    best=F(-1); steps=[]
    for cost,value in enumerate(values):
        if value>best: steps.append((cost,value));best=value
    curve=[(r['minimum_budget'],F(r['dci_exact'])) for r in result['budget_breakpoints']]
    assert steps==curve and best==F(result['exact']['dci_exact'])
    print(path, 'all integer budgets verified',budget+1,'breakpoints',[(c,str(f)) for c,f in curve])
