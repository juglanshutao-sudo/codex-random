import csv,json
from collections import deque,Counter
from fractions import Fraction
import sympy as sp
from pathlib import Path
base=Path("evidence/census")
summary=json.loads((base/'summary.json').read_text()); w,h=4,3
nodes=list(range(w*h))
edges=[(u,v) for u in nodes for v in nodes if u<v and abs(u%w-v%w)+abs(u//w-v//w)==1]
assert list(map(tuple,summary['edge_order']))==edges
lap=sp.zeros(len(nodes))
for u,v in edges:
    lap[u,u]+=1;lap[v,v]+=1;lap[u,v]-=1;lap[v,u]-=1
num=int(lap[:-1,:-1].det())
def dist(neighbors, root):
    ds={root:0};q=deque([root])
    while q:
        u=q.popleft()
        for v in neighbors[u]:
            if v not in ds:
                ds[v]=ds[u]+1;q.append(v)
    return ds
seen=set();tails=Counter();roots=0;witness={}
for row in csv.DictReader((base/'trees.csv').open()):
    mask=int(row['mask']);assert mask not in seen and mask.bit_count()==len(nodes)-1;seen.add(mask)
    ad=[[] for _ in nodes]
    for i,(u,v) in enumerate(edges):
        if mask&(1<<i): ad[u].append(v);ad[v].append(u)
    matrix=[dist(ad,u) for u in nodes]
    assert len(matrix[0])==len(nodes)
    lens=sorted(matrix[u][v] for u,v in edges);tail=lens[(95*len(lens)+99)//100-1]
    mean=Fraction(sum(lens),len(lens));root=all(matrix[0][i]==i%w+i//w for i in nodes)
    assert mean==Fraction(row['edge_mean']) and tail==int(row['edge_p95'])==int(row['edge_max'])==max(lens)
    assert str(root)==row['preserves_root_distances'];roots+=root;tails[tail]+=1
    if mask in (16339,128362):witness[mask]=(str(mean),tail)
assert num==len(seen)==2415 and roots==64 and witness=={16339:('33/17',7),128362:('35/17',5)}
print('Sympy matrix-tree determinant',num,'complete distinct mask rows',len(seen),'root-distance preserving',roots)
print('Independent edge tail census',sorted(tails.items()),'p95 equals edge maximum at 17 edges')
print('Verified reversal',witness)
