"""Independent exact tree enumeration on the 2-by-3 ladder using an all-pairs distance oracle."""
import csv
import gzip
import itertools
import json
import math
import statistics
import subprocess
import sys
import tempfile
from collections import Counter,defaultdict
from pathlib import Path

def undirected_dist(n,edges):
    d=[[0 if i==j else n for j in range(n)] for i in range(n)]
    for a,b in edges:
        d[a][b]=d[b][a]=1
    for t in range(n):
        for i in range(n):
            for j in range(n):
                d[i][j]=min(d[i][j],d[i][t]+d[t][j])
    return d

def invoke(config,path,status=0):
    fn=path.parent/"config.json"
    fn.write_text(json.dumps(config))
    result=subprocess.run([sys.executable,"-B","study.py","--config",str(fn),"--out",str(path)],text=True,capture_output=True)
    assert result.returncode==status,result
    return (result.stdout or result.stderr).strip()

main=Path(sys.argv[1])
for name in ("routes.csv.gz","config.json","trials.csv","summary.json"):
    assert (main/name).read_bytes()==(Path("evidence/study")/name).read_bytes()
print("All four default result files match the recorded bytes.")
groups=defaultdict(list)
with gzip.open(main/"routes.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        if r["group"]=="edge":
            assert int(r["graph_distance"])==1
            groups[r["case"],r["method"],r["rep"]].append(int(r["tree_distance"]))
for name,method in sorted({(a,b) for a,b,_ in groups}):
    sets=[v for (a,b,_),v in groups.items() if (a,b)==(name,method)]
    tails=[sorted(x)[math.ceil(len(x)*.95)-1] for x in sets]
    print(name,method,"trees",len(tails),"median p95",statistics.median(tails),"largest edge trip",max(map(max,sets)))
edges=sorted([(0,1),(0,3),(1,2),(1,4),(2,5),(3,4),(4,5)])
base=undirected_dist(6,edges)
trees={}
for keep in itertools.combinations(range(len(edges)),5):
    d=undirected_dist(6,[edges[i] for i in keep])
    if max(map(max,d))<6:
        trees[sum(1<<i for i in keep)]=d
assert len(trees)==15
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    ladder={"name":"ladder","width":3,"height":2,"root":[0,0],"pairs":[[[0,0],[2,1]]]}
    cfg={"seed":127421,"trials":3000,"cases":[ladder]}
    print(invoke(cfg,tmp/"ladder").splitlines()[:2])
    lookup={}
    counts=Counter()
    with (tmp/"ladder"/"trials.csv").open() as f:
        for r in csv.DictReader(f):
            mask=int(r["tree_mask"],16)
            assert mask in trees
            lookup[r["method"],r["rep"]]=trees[mask]
            if r["method"]=="wilson":
                counts[mask]+=1
    trips=0
    with gzip.open(tmp/"ladder"/"routes.csv.gz","rt") as f:
        for r in csv.DictReader(f):
            u,v=int(r["u"]),int(r["v"])
            dd=lookup[r["method"],r["rep"]][u][v]
            assert (dd,base[u][v])==(int(r["tree_distance"]),int(r["graph_distance"]))
            if r["method"]=="bfs" and u==0:
                assert dd==base[u][v]
            trips+=1
    print("Independently verified ladder routes",trips,"Wilson frequency by exact tree",
          [counts[i] for i in sorted(trees)])
    print("Pearson diagnostic over 15 equiprobable outcomes",sum((c-200)**2/200 for c in counts.values()))
    ladder["blocked"]=[[1,0],[1,1]]
    print("Disconnected ladder",invoke(cfg,tmp/"bad",status=2))
    assert not (tmp/"bad").exists()
