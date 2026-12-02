# Executable independent V3 check

Run this from the archived project directory. The Markdown file preserves the exact command.

```sh
python3 -B - <<'PY'
import itertools,csv,math,statistics,sys,subprocess,tempfile,json
from collections import Counter,deque
from fractions import Fraction as F
from pathlib import Path
# Generate spanning trees by deleting edges from cycles, testing unique masks only, starting from full graph.
N=12;edges=sorted((u,v) for u,v in itertools.combinations(range(N),2) if abs(u%4-v%4)+abs(u//4-v//4)==1)
todo=[(1<<len(edges))-1];seen=set();results={}
while todo:
    mask=todo.pop()
    if mask in seen:continue
    seen.add(mask); adj=[[] for _ in range(N)]
    for i,(a,b) in enumerate(edges):
        if mask>>i&1:adj[a].append((b,i));adj[b].append((a,i))
    par={0:(None,None)};depth={0:0};q=deque([0])
    while q:
        x=q.popleft()
        for y,i in adj[x]:
            if y not in par:par[y]=(x,i);depth[y]=depth[x]+1;q.append(y)
    tree_indices={i for _,i in par.values() if i is not None}
    surplus=next((i for i in range(len(edges)) if mask>>i&1 and i not in tree_indices),None)
    if surplus is not None:
        x,y=edges[surplus];cyc=[surplus]
        while x!=y:
            if depth[x]>=depth[y]:x,i=par[x];cyc.append(i)
            else:y,i=par[y];cyc.append(i)
        todo.extend(mask^(1<<i) for i in cyc)
        continue
    lengths=[]
    for x,y in edges:
        length=0
        while x!=y:
            if depth[x]>=depth[y]:x=par[x][0]
            else:y=par[y][0]
            length+=1
        lengths.append(length)
    results[mask]=(F(sum(lengths),len(lengths)),sorted(lengths)[math.ceil(.95*len(lengths))-1],max(lengths),all(depth[v]==v//4+v%4 for v in range(N)))
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)/'census';subprocess.run([sys.executable,'-B','census.py','4','3',str(dest)],check=True)
    for name in ['summary.json','trees.csv']:assert (dest/name).read_bytes()==(Path('evidence/census')/name).read_bytes()
pub={int(r['mask']):(F(r['edge_mean']),int(r['edge_p95']),int(r['edge_max']),r['preserves_root_distances']=='True') for r in csv.DictReader(open('evidence/census/trees.csv'))}
assert pub==results
print('Independently enumerated',len(results),'trees with exact mask/mean/p95/max/root identity on every row.')
print('Preserve all distances from corner',sum(x[3] for x in results.values()),'p95 counts',dict(sorted(Counter(x[1] for x in results.values()).items())))
print('Strict mean/p95 reversal',[(i,str(results[i][0]),results[i][1]) for i in (16339,128362)])
PY
```
