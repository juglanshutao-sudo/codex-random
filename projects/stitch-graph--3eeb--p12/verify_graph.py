"""Independent shortest walk over (current vertex, covered edge mask)."""
from heapq import heappop, heappush
from itertools import combinations
import networkx as nx
from route import open_postman


def oracle(g):
    edges = list(g.edges(data=True, keys=True))
    adj = {v: [] for v in g}
    for i, (a,b,_,d) in enumerate(edges):
        for x,y in [(a,b),(b,a)]:
            adj[x].append((y,1<<i,d['weight']))
    frontier = [(0,v,0) for v in sorted(g)]
    seen = set()
    while frontier:
        cost, v, mask = heappop(frontier)
        if mask == (1<<len(edges))-1:
            return cost
        if (v,mask) in seen:
            continue
        seen.add((v,mask))
        for w, bit, weight in adj[v]:
            heappush(frontier,(cost+weight,w,mask|bit))


def check(g):
    path = open_postman(g)
    assert all(a[1]==b[0] for a,b in zip(path,path[1:]))
    assert sorted(p[2] for p in path if not p[3]) == sorted(d['id'] for _,_,d in g.edges(data=True))
    a = sum(p[-1] for p in path)
    b = oracle(g)
    assert a == b, (a,b)
    return a


if __name__ == '__main__':
    count=0
    for n in range(2,6):
        candidates=list(combinations(range(n),2))
        for mask in range(1,1<<len(candidates)):
            g=nx.MultiGraph()
            g.add_nodes_from(range(n))
            for i,(a,b) in enumerate(candidates):
                if mask&(1<<i):
                    g.add_edge(a,b,id=str(i),weight=1+(i*7+mask)%13)
            if nx.is_connected(g):
                check(g)
                count+=1
    g=nx.MultiGraph()
    for i,w in enumerate([8,2,5,11]):
        g.add_edge(0,i+1,weight=w,id=str(i))
    first=check(g)
    g.add_edge(0,2,weight=4,id='parallel')
    print(f'{count} labeled connected weighted simple graphs (2–5 vertices): all equal independent shortest-walk oracle')
    print('four-arm star (8,2,5,11): total',first,'required',26,'repeat',first-26)
    print('same graph with parallel edge (4): total',check(g))
