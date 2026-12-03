"""Audit all 31 two-row wirings of widths 2 and 1, then each origin and destination."""
from pathlib import Path
from collections import deque, Counter
from itertools import product, permutations
from importlib import util
import sys, json, subprocess, tempfile, hashlib
root=Path(sys.argv[1]).resolve()
def module(name):
    spec=util.spec_from_file_location(name,root/'src'/(name+'.py')); obj=util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj);return obj
solver,checker=module('solve'),module('check')
# Read left to right as ordinary mechanical states, hard-code the complete two-ring line
a={'00':{'1':'01'}, '01':{'1':'00','2':'11'},'11':{'1':'10','2':'01'},'10':{'1':'11'}}
b={'0':{'1':'1'},'1':{'1':'0'}}
rods=[(1,0),(2,0),(0,1),(1,1),(2,1)]
states=list(product(a,b))
outcomes=Counter();tested=0;budgets=0
for mask in range(1,32):
    present=[r for j,r in enumerate(rods) if mask>>j&1]
    neighbors={}
    for s in states:
        neighbors[s]=set()
        for ra,rb in present:
            x=a[s[0]].get(str(ra)) if ra else s[0];y=b[s[1]].get(str(rb)) if rb else s[1]
            if x is not None and y is not None:neighbors[s].add((x,y))
    for s in states:
        dist={s:0};q=deque([s])
        while q:
            now=q.popleft()
            for n in neighbors[now]-dist.keys():dist[n]=dist[now]+1;q.append(n)
        for t in states:
            data=dict(title='fixture',rows=[2,1],start=list(s),goal=list(t),latches={str(j):list(r) for j,r in enumerate(present)})
            board=solver.Board.parse(data)
            for cap in [200000,0,1,2]:
                proof=solver.search(board,cap); tag=proof['status']; truth=dist.get(t);tested+=1
                if tag=='budget':
                    assert cap<200000 and proof['expanded']==cap and (truth is None or proof['frontier_lower_bound']<=truth)
                    budgets+=1
                else:
                    assert tag==('shortest' if truth is not None else 'unreachable')
                    if tag=='shortest':assert proof['distance']==truth
                    else:assert set(proof['closure'])=={':'.join(u) for u in dist}
                    checker.verify(data,proof)
                if cap==200000:outcomes[tag]+=1
print('31 wirings, 8 origins, 8 destinations, 4 budgets:',tested,'searches;',dict(outcomes),'full;',budgets,'unresolved')
