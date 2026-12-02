"""Independent shortest route on all 36 published cards, using only their dimensions."""
from collections import deque
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
root=Path(sys.argv[1]).resolve()
js="process.stdout.write(JSON.stringify(require('./levels').challengeLevels(require('./atlas'))))"
levels=json.loads(subprocess.check_output(['node','-e',js],cwd=root))
def shortest(level,wait,first=None):
    ps=level['people']
    everyone=frozenset(range(len(ps)))
    target=len(ps)
    boats=[(frozenset(c),sum(ps[i]['weight'] for i in c),sum(1<<i for i in c)) for n in range(1,len(ps)+1) for c in combinations(everyone,n)]
    if wait: boats=[(frozenset(),0,0)]+boats
    deadline=level['deadline']
    margins={}
    for b in range(1,deadline+1):
        margins[b]={c:sum((ps[i]['light'] if b<ps[i]['until'] else 0)-ps[i]['need'] for i in c) for c in [frozenset()]+[item[0] for item in boats]}
    seen=set()
    todo=deque([(frozenset(),0,())])
    while todo:
        east,side,path=todo.popleft()
        if len(east)==target: return path
        time=len(path)
        key=(east,side,time)
        if time>=deadline or key in seen: continue
        seen.add(key)
        allowed=east if side else everyone-east
        for g,m,mask in boats:
            if time==0 and first is not None and mask!=first: continue
            if m>level['tides'][time%len(level['tides'])] or not g<=allowed: continue
            then_side=side^(mask>0)
            after=east^g
            if (margins[time+1][after]+then_side*level['boatLamp']>=0 and
                margins[time+1][everyone-after]+(1-then_side)*level['boatLamp']>=0):
                todo.append((after,then_side,path+(mask,)))
data=[]
for l in levels:
    route=shortest(l,True)
    assert route and len(route)==l['shortest']
    if l['tier']==1: assert shortest(l,False) is None
    viable=[m for m in range(1<<len(l['people'])) if shortest(l,True,m) is not None]
    def legal_first(m):
        aboard=[p for i,p in enumerate(l['people']) if m & 1<<i]
        stayed=[p for i,p in enumerate(l['people']) if not m & 1<<i]
        if sum(p['weight'] for p in aboard)>l['tides'][0]: return False
        def margin(g): return sum((p['light'] if p['until']>1 else 0)-p['need'] for p in g)
        return margin(aboard)+(l['boatLamp'] if m else 0)>=0 and margin(stayed)+(0 if m else l['boatLamp'])>=0
    legal=[m for m in range(1<<len(l['people'])) if legal_first(m)]
    assert len(legal)==l['first'] and len(viable)==l['viable']
    if l['tier']==2: assert 1<=len(viable)<=2
    data.append(dict(title=l['title'],id=l['id'],route=route,steps=len(route),legal=legal,viable=viable))
out=Path(sys.argv[2])
out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print('validated',len(data),'shortest routes and all 12 forced-wait cards')
