"""Run from frozen P04 project directory. Enumerate all 3x2 spanning trees independently."""
from collections import Counter, deque
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
import csv, json, subprocess, sys
edges=sorted([(0,1),(1,2),(3,4),(4,5),(0,3),(1,4),(2,5)])
def distances(e,root):
    q=deque([root]); dist={root:0}
    while q:
        u=q.popleft()
        for x,y in e:
            if x==u or y==u:
                v=x if y==u else y
                if v not in dist:
                    dist[v]=dist[u]+1; q.append(v)
    return dist
legal={}
for inds in combinations(range(7),5):
    tree=[edges[i] for i in inds]
    if len(distances(tree,0))==6:
        mask=sum(2**i for i in inds)
        legal[mask]=max(distances(tree,u)[v] for u,v in edges)
print('Exact uniform tree count',len(legal),'edge p95 counts',sorted(Counter(legal.values()).items()))
with TemporaryDirectory() as t:
    cfg=Path(t)/'cfg.json'; out=Path(t)/'run'
    cfg.write_text(json.dumps({'seed':4811,'trials':1024,'cases':[{'name':'ladder','width':3,'height':2,'root':[0,0]}]}))
    ret=subprocess.run([sys.executable,'-B','study.py','--config',str(cfg),'--out',str(out)],capture_output=True,text=True,check=True)
    print('CLI output:',ret.stdout.splitlines()[1])
    rows=list(csv.DictReader((out/'trials.csv').open()))
    for method in ['wilson','bfs']:
        sub=[r for r in rows if r['method']==method]
        counts=Counter(int(r['tree_mask'],16) for r in sub)
        assert all(legal[int(r['tree_mask'],16)] == float(r['edge_p95']) for r in sub)
        print(method,len(counts),'distinct / range of frequencies',min(counts.values()),max(counts.values()),'median p95',median(float(r['edge_p95']) for r in sub))
        if method=='wilson': assert counts.keys()==legal.keys()
rows=list(csv.DictReader(open('evidence/study/trials.csv')))
for case in sorted({r['case'] for r in rows}):
    w=[int(float(r['edge_p95'])) for r in rows if r['case']==case and r['method']=='wilson']
    b=[int(float(r['edge_p95'])) for r in rows if r['case']==case and r['method']=='bfs']
    print(case,'cross-pair lower/tied/higher among',len(w)*len(b),[sum(sign(a,c) for a in w for c in b) for sign in (lambda a,c:a<c,lambda a,c:a==c,lambda a,c:a>c)])
