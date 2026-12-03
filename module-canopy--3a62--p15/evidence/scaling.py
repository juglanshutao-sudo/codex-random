"""Measure decompose and reopen independently; optionally compare a pinned external solver."""
import argparse
import csv
from itertools import combinations,product
import json
from pathlib import Path
import random
import sys
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canopy_core import Graph, expand


def fixture(name, size, edge_pairs):
    names = [f"λ{i:03}" for i in range(size)]
    graph = {"vertices": names, "edges": [[names[i], names[j]] for i,j in sorted(edge_pairs)]}
    return name, graph


def fixtures():
    for size in (17,64,128):
        yield fixture(f"path-{size}",size,[(i,i+1) for i in range(size-1)])
    yield fixture("cycle-128",128,[(i,i+1) for i in range(127)]+[(0,127)])
    yield fixture("bipartite-64-64",128,product(range(64),range(64,128)))
    yield fixture("alternating-depth-127",128,[(i,j) for i,j in combinations(range(128),2) if j%2])
    # C5 contains a 24-leaf alternating threshold, a 20-leaf bipartite graph,
    # a P17, a 16-clique and a singleton. Two distinct prime levels survive.
    blocks=[range(24),range(24,44),range(44,61),range(61,77),[77]]
    nested=[(i,j) for i,j in combinations(blocks[0],2) if j%2]
    nested.extend(product(range(24,34),range(34,44)))
    nested.extend((v,v+1) for v in range(44,60))
    nested.extend(combinations(blocks[3],2))
    for a,b in ((0,1),(1,2),(2,3),(3,4),(0,4)):
        nested.extend(product(blocks[a],blocks[b]))
    yield fixture("nested-cycle-78",78,nested)
    rng=random.Random(1515)
    yield fixture("seeded-dense-73",73,[p for p in combinations(range(73),2) if rng.random()<0.71])


def external_tree(data):
    import networkx as nx
    from modular.MDTree import modular_decomposition
    graph=nx.Graph()
    graph.add_nodes_from(data["vertices"])
    graph.add_edges_from(data["edges"])
    order={v:i for i,v in enumerate(data["vertices"])}
    root=modular_decomposition(graph,solver="linear").root

    def convert(node):
        if node.data.is_vertex_node():
            v=node.data.vertex
            return [v], {"vertex":v}
        bags=sorted([convert(c) for c in node.get_children()], key=lambda pair:min(order[v] for v in pair[0]))
        pairs=[]
        for i,j in combinations(range(len(bags)),2):
            edge_states={graph.has_edge(a,b) for a,b in product(bags[i][0],bags[j][0])}
            assert len(edge_states)==1
            if True in edge_states:
                pairs.append([i,j])
        kind="prime" if node.data.is_prime_node() else ("series" if node.data.is_join_node() else "parallel")
        return [v for labels,_ in bags for v in labels], {"kind":kind,"edges":pairs,"children":[tree for _,tree in bags]}

    return convert(root)[1]


def scale_summary(root):
    if "vertex" in root:
        return 1,0
    nested=[scale_summary(c) for c in root["children"]]
    return 1+sum(n for n,_ in nested),1+max(d for _,d in nested)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external",action="store_true",help="requires mogproject solver plus networkx and numpy")
    args=parser.parse_args()
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(["fixture","order","edges","strong","depth","decompose_ms","reopen_expand_ms","labelled_replay","external_tree_and_quotients"])
    for name,graph in fixtures():
        g=Graph(graph)
        t0=perf_counter()
        certificate=g.decompose()
        t1=perf_counter()
        saved=json.dumps(certificate)
        t2=perf_counter()
        restored=expand(json.loads(saved))
        t3=perf_counter()
        assert restored==graph,name
        if args.external:
            assert external_tree(graph)==certificate["root"],name
        count,depth=scale_summary(certificate["root"])
        writer.writerow([name,len(graph["vertices"]),len(graph["edges"]),count,depth,
                         round(1000*(t1-t0),3),round(1000*(t3-t2),3),"equal",
                         "equal" if args.external else "not-run"])
        sys.stdout.flush()


if __name__=="__main__":
    main()
