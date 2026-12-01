# Independent check

Execute from the archived project directory. Raw output is saved in `independent.log`.

```sh
python3 -B - <<'PY'
import itertools,math,statistics,subprocess,sys,random,csv,json,gzip,tempfile
from collections import Counter,defaultdict,deque
from pathlib import Path
points=list(range(6))
edges=[(a,b) for a,b in itertools.combinations(points,2) if abs(a//3-b//3)+abs(a%3-b%3)==1]
adj={a:[] for a in points}
for a,b in edges: adj[a].append(b);adj[b].append(a)
def mask(edgeset):
    return sum(1<<i for i,e in enumerate(edges) if e in edgeset)
def reach(order):
    seen={0}; q=deque([0]); selected=set()
    while q:
        a=q.popleft()
        for b in order[a]:
            if b not in seen: seen.add(b);q.append(b);selected.add(tuple(sorted((a,b))))
    return selected
all_trees=set()
for es in itertools.combinations(edges,5):
    graph={a:[b for b in adj[a] if tuple(sorted((a,b))) in es] for a in points}
    if len(reach(graph))==5:all_trees.add(mask(es))
weights=Counter()
for order in itertools.product(*(itertools.permutations(adj[a]) for a in points)):
    weights[mask(reach(order))]+=1
assert len(all_trees)==15
with tempfile.TemporaryDirectory() as tmp:
    directory=Path(tmp);cfg=directory/'cfg.json';out=directory/'out'
    spec={'name':'six','width':3,'height':2,'root':[0,0],'pairs':[[[0,1],[2,1]]]}
    cfg.write_text(json.dumps({'seed':72179,'trials':4096,'cases':[spec]}))
    command=[sys.executable,'-B','study.py','--config',str(cfg),'--out',str(out)]
    r=subprocess.run(command,text=True,capture_output=True);assert r.returncode==0,r.stderr;print(r.stdout,end='')
    trials=list(csv.DictReader((out/'trials.csv').open()))
    for m,expected in [('wilson',dict.fromkeys(all_trees,1)),('bfs',weights)]:
        c=Counter(int(r['tree_mask'],16) for r in trials if r['method']==m)
        assert set(c)==set(expected)
        tv=.5*sum(abs(c[k]/sum(c.values())-v/sum(expected.values())) for k,v in expected.items())
        print(m,'exact support',len(expected),'trees',sum(c.values()),'TV to independently enumerated law',round(tv,5))
        print('counts by mask',sorted(c.items()))
    spec['blocked']=[[1,1],[1,0]]
    cfg.write_text(json.dumps({'seed':72179,'trials':1,'cases':[spec]}));out=directory/'bad'
    bad=subprocess.run([sys.executable,'-B','study.py','--config',str(cfg),'--out',str(out)],text=True,capture_output=True)
    print('disconnected:',bad.returncode,bad.stderr.strip(),'exists=',out.exists());assert bad.returncode==2 and not out.exists()
groups=defaultdict(list);roots=Counter();counts=Counter()
with gzip.open('evidence/study/routes.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        key=(r['case'],r['method']);counts[key]+=1
        if r['group']=='edge':
            assert r['graph_distance']=='1'
            groups[key+(r['rep'],)].append(int(r['tree_distance']))
        if r['group']=='root' and r['method']=='bfs':assert r['graph_distance']==r['tree_distance'];roots[key]+=1
tails=defaultdict(list)
for (case,method,rep),hops in groups.items():
    tails[case,method].append(sorted(hops)[math.ceil(.95*len(hops))-1])
assert sum(counts.values())==60720 and sum(roots.values())==10920
for k,v in sorted(tails.items()):print(k,'tree count',len(v),'median of edge p95',statistics.median(v),'route rows',counts[k])
print('BFS root controls',sum(roots.values()))
PY
```
