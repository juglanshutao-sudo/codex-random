import csv, random, sys
from itertools import combinations
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from graphs import Graph, family
from symbolic import eliminate
from oracle import exact

rows=list(csv.DictReader(open('/tmp/fe49-p03-independent.tsv'), delimiter='\t'))
assert len(rows)==414
assert all(int(r['nnz'])==int(r['n'])+int(r['m'])+int(r['fill']) for r in rows)
print('raw rows',len(rows),'storage identities correct')
for h in (2,7,8):
    n=2**h
    print('BFS height',h,[(r.fill,r.peak) for r in (eliminate(family('tree',h),m) for m in ('natural','static','dynamic'))])
    assert eliminate(family('tree',h),'natural').fill==(n-1)**2
for size in (2,3,8,17,50):
    graph=family('chain',size)
    fills=[]
    for seed in range(80):
        p=list(range(graph.n))
        random.Random(seed).shuffle(p)
        result=eliminate(Graph(graph.n,[(p[x],p[y]) for x,y in graph.edges]),'dynamic')
        assert all(len(s.added)==1 for s in result.steps[:size-1])
        fills.append(result.fill)
    print('chain',size,'80 shuffles',min(fills),max(fills))
assert exact(Graph(0,[]))['peak']['value']==0
assert exact(Graph(9,combinations(range(9),2)))['fill']['value']==0
print('empty + complete exact checks OK')
