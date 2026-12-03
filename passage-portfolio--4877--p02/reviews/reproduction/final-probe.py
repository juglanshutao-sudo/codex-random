"""Independent all-budget tree oracle, including an improvement below display precision."""
import json
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import subprocess
import sys
import tempfile

def score(r, fixed):
    adj = {k:[] for k in r['reaches']}
    for edge in r['barriers']:
        u,v = edge['a'],edge['b']
        p = F(1) if edge['id'] in fixed else F(str(edge['passage']))
        adj[u].append((v,p))
        adj[v].append((u,p))
    s = 0
    for start, w in r['reaches'].items():
        todo = [(start,None,F(1))]
        while todo:
            node, parent, val = todo.pop()
            s += val*w*r['reaches'][node]
            todo.extend((other,node,val*p) for other,p in adj[node] if other!=parent)
    return 100*s/sum(r['reaches'].values())**2

def verify(r):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d)/'input.json'
        f.write_text(json.dumps(r))
        o = json.loads(subprocess.check_output([sys.executable,'plan.py',str(f),'--curve','--verify']))
    edges = r['barriers']
    opts = [(sum(e['cost'] for e in group), score(r,{e['id'] for e in group}))
            for n in range(len(edges)+1) for group in combinations(edges,n)
            if sum(e['cost'] for e in group) <= r['budget']]
    best = {}
    for k in range(r['budget']+1):
        top = max(v for spend,v in opts if spend<=k)
        if not best or top > max(best.values()):
            best[k] = top
    got = {x['minimum_budget']:F(x['dci_exact']) for x in o['budget_breakpoints']}
    assert got == best
    for x in o['budget_breakpoints']:
        assert score(r,x['ids'])==F(x['dci_exact'])
    print('budget breakpoints', {k:str(v) for k,v in best.items()})
    return o
w = json.loads(Path('evidence/witness.json').read_text())
w['budget'] = sum(e['cost'] for e in w['barriers'])
verify(w)
W = 10**16
r = dict(budget=3, reaches={'large':W,'small':1}, barriers=[dict(id='gate',a='large',b='small',passage=0,cost=3)])
o=verify(r)
gain=F(200*W,(1+W)**2)
assert F(o['exact']['gain_points_exact'])==gain and F(o['greedy_steps'][0]['points_per_cost_exact'])==gain/3
print('closed gate rounded',o['exact']['gain_points'],'exact',gain,'per unit cost',gain/3)
r['barriers'][0]['passage']=1
o=verify(r)
assert F(o['exact']['gain_points_exact'])==0 and o['lost_gain_fraction_exact'] is None
print('open gate', o['exact']['gain_points_exact'],'loss',o['lost_gain_fraction_exact'])
