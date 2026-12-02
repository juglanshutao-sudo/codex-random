import itertools
import random
import sys
from fractions import Fraction
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from solve import solve
from verify import check
from graph_io import Edge, Graph

def oracle(graph):
    cheap = {}
    for e in graph.edges:
        pair = (e.u,e.v)
        cheap[pair] = min(cheap.get(pair,e.w),e.w)
    best = None
    for k in range(1,graph.n+1):
        for path in itertools.permutations(range(graph.n),k):
            if path[0]!=min(path):
                continue
            pairs = list(zip(path,path[1:] + path[:1]))
            if all(pair in cheap for pair in pairs):
                mean = Fraction(sum(cheap[pair] for pair in pairs),k)
                best = mean if best is None else min(mean,best)
    return best

rng=random.Random(412331)
for _ in range(150):
    n=rng.randrange(1,7)
    es=tuple(Edge(str(i),rng.randrange(n),rng.randrange(n),rng.randrange(-11,12)) for i in range(rng.randrange(19)))
    g=Graph(n,es)
    potential=[rng.randrange(-2**92,2**92) for _ in range(n)]
    transformed=Graph(n,tuple(e._replace(w=e.w+potential[e.v]-potential[e.u]) for e in reversed(es)))
    for graph in (g,transformed):
        cert,stats=solve(graph)
        value=Fraction(*cert['mean']) if 'mean' in cert else None
        assert value==oracle(g) and check(graph,cert)['valid']
print("150 multigraphs, each also checked after reversing input and adding vertex potential differences; 300 certificate/oracle matches")
for n in (16,64,256):
    edges=[Edge(str(i),i,i+1,-1) for i in range(n-1)]
    for name,order in (("forward",edges),("reverse",list(reversed(edges)))):
        g=Graph(n,tuple([Edge('loop',0,0,0)]+order))
        cert,stats=solve(g)
        print("n",n,"order",name,"mean",cert["mean"],"DP scans",stats['dp_scans'],
              "BF scans",stats['bf_scans'],"all edges verified",check(g,cert)['edges_checked'])
