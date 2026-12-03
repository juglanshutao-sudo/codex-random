"""Independent matching review; run from the repository root, no tree writes."""
from functools import lru_cache
import json
from pathlib import Path
import random
import sys
sys.dont_write_bytecode = True
ROOT = Path.cwd() / "matching-sensitivity--aab35e--p03"
if not ROOT.is_dir():
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from matching import Graph

def oracle(n, m, edges, old, removed=None):
    old = frozenset(old)
    rows = [[j for j in range(m) if (i, j) in edges and (i, j) != removed] for i in range(n)]
    @lru_cache(None)
    def choose(i, used):
        if i == n:
            return (0, 0, ())
        best = choose(i+1, used)
        for j in rows[i]:
            if used >> j & 1:
                continue
            size, keep, tail = choose(i+1, used | 1 << j)
            best = max(best, (size+1, keep + ((i,j) in old), ((i,j),) + tail))
        return best
    return choose(0, 0)

def check_graph(n, m, edges, old):
    graph = Graph([str(i) for i in range(n)], [str(j) for j in range(m)], list(edges), list(old))
    for edge in edges:
        sz, retained, _ = oracle(n, m, edges, old, edge)
        got = graph.delete(edge)
        assert got["size"] == sz and got["cost"] == (len(old)-retained if sz == len(old) else None)
        answer = set(got["matching"])
        assert answer <= (edges - {edge}) and len(answer) == sz
        assert len({i for i,j in answer}) == sz == len({j for i,j in answer})
        if sz < len(old):
            c = got["cover"]
            assert len(c["left"])+len(c["right"]) == sz
            assert all(i in c["left"] or j in c["right"] for i,j in edges - {edge})
    return len(edges)

rng = random.Random(126731)
count = 0
rows = []
for n,m in [(5,7),(7,5),(6,6)]:
    subtotal=0
    for seed in range(12):
        edges={(i,j) for i in range(n) for j in range(m) if rng.random() < (0.2+seed*.045)}
        _,_,old=oracle(n,m,edges,set())
        subtotal+=check_graph(n,m,edges,old)
    rows.append([n,m,subtotal])
    count+=subtotal
shift=json.loads((ROOT/"examples/shift.json").read_text())
g=Graph.from_json(shift)
shift_values=[(e, g.delete(e)["size"],g.delete(e)["cost"]) for e in [(0,0),(3,3),(5,5)]]
assert [cost for _,_,cost in shift_values]==[3,2,None]
ring={(i,i) for i in range(64)}|{(i,(i+1)%64) for i in range(64)}
ring_g = Graph([str(i) for i in range(64)], [str(i) for i in range(64)], list(ring), [(i,i) for i in range(64)])
repair=ring_g.delete((30,30))
assert (repair["size"],repair["cost"],len(repair["path"]))==(64,64,127)
# Both sides have an isolated vertex. Preserve rank while adding an edge, then raise it.
steps=[]
for E in [{(0,0),(1,0)}, {(0,0),(1,0),(1,1)}, {(0,0),(1,0),(1,1),(0,1)}]:
    g=Graph(["A","B","Z"],["a","b","z"],list(E))
    steps.append([len(g.baseline), sorted(e for e in E if g.delete(e)["loss"])])
assert [(k,len(c)) for k,c in steps]==[(1,0),(2,2),(2,0)]
print(json.dumps(dict(proof="r_replay DP maximizes (cardinality, old edges retained)",random_shapes=rows,checked_deletions=count,shift=shift_values,ring=[repair["size"],repair["cost"],len(repair["path"])],unsaturated=steps)))
