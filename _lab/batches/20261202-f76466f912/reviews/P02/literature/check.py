"""Run with the reviewed project as the working directory."""
import collections,json,pathlib,subprocess
fixture=pathlib.Path(__file__).with_name("cube6.json")
def cli(*args):
    return json.loads(subprocess.check_output(["python","-B","lab.py",*map(str,args)]))
g=cli("--input",fixture,"graph")
edges=collections.defaultdict(dict)
for e in g["edges"]:
    edges[e["source"]][e["rotation"]]=e["target"]
def walks(state):
    if state==g["end"]: return [()]
    return [(move,*rest) for move,node in edges[state].items() for rest in walks(node)]
paths=set(walks(g["start"]))
adj={p:{q for i in range(len(p)-1) if (q:=p[:i]+(p[i+1],p[i])+p[i+2:]) in paths} for p in paths}
seen=set();pending=[next(iter(paths))]
while pending:
    p=pending.pop()
    if p in seen: continue
    seen.add(p);pending.extend(adj[p]-seen)
assert seen==paths
assert all(cli("--input",fixture,"walk",*p)["trace"][-1]==g["end"] for p in paths)
print("cube",g["oracle"],"rotations",len(g["rotations"]),"diamonds",len(g["diamonds"]),"paths",len(paths))
print("swap graph",len(seen),"reachable","degrees", sorted(map(len,adj.values())))
print("original",cli("graph")["oracle"],"paths",cli("graph")["paths"])
sw=cli("swap","left",0,1)
print("edit",sw["after"]["oracle"],sw["after"]["paths"],sw["change"]["removed"])
print("sweep",len(cli("sweep")),"sample",cli("sample","--seed",402,"--repeats",200)["summary"])
