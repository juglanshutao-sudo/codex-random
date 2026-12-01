# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from atlas import Feature, Map, graph, exact, first_fit, swap_search, low_degree
from itertools import product
from random import Random
import json, csv
from pathlib import Path
rng=Random(195471)
def optimum(m):
    options=[]
    for p in m.features:
        opts=[0]
        for c in p.corners:
            x=p.x-(p.w if 'W' in c else 0); y=p.y-(p.h if 'S' in c else 0)
            if min(x,y)<0 or x+p.w>m.width or y+p.h>m.height: continue
            if any(x<q.x<x+p.w and y<q.y<y+p.h for q in m.features):continue
            opts.append(sum(1<<(j*m.width+i) for j in range(y,y+p.h) for i in range(x,x+p.w)))
        options.append(opts)
    def rec(i,mask):
        if i==len(options):return 0
        return max(bool(a)+rec(i+1,a|mask) for a in options[i] if not a&mask)
    return rec(0,0)
counts={'exact':0,'swap':0,'low':0,'first':0}
for s in range(250):
    pts=tuple(Feature(i,rng.randrange(8),rng.randrange(8),rng.randrange(1,5),rng.randrange(1,4),tuple(c for c in ('NE','NW','SE','SW') if rng.randrange(3))) for i in range(6))
    m=Map(str(s),7,7,pts); expected=optimum(m)
    for case in (m,m.reversed()):
        g=graph(case)
        for k,fn in [('exact',exact),('swap',swap_search),('low',low_degree),('first',first_fit)]:
            actual=len(fn(g).picks); assert actual <= expected
            if k=='exact':assert actual==expected
            counts[k]+=actual
print('250 edge-heavy integer maps; both traversals; selection totals',counts)
rows=list(csv.DictReader((PROJECT / 'evidence/scores.csv').open()))
rr=[r for r in rows if r['family'] in ['cluster','corridor'] and r['order']=='forward']
sums={method:sum(int(r['coverage']) for r in rr if r['solver']==method) for method in ['first_fit','low_degree','swap','exact']}
print('40 crowded forward totals',sums,'recovery',(sums['swap']-sums['first_fit'])/(sums['exact']-sums['first_fit']))
