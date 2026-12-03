"""Independent small-graph oracle, certificate checks, and deterministic sweep."""
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from structure import write as write_structure
from experiment import run
from cohorts import costs, example, pair, write as write_cohorts
from matching import Graph, Invalid

ROOT = Path(__file__).resolve().parent


def possible_matchings(n, m):
    """Enumerate edge subsets by vertex combinations and column permutations."""
    records = []
    for k in range(min(n, m), -1, -1):
        for left in itertools.combinations(range(n), k):
            for right in itertools.permutations(range(m), k):
                records.append((k, sum(1 << (i*m+j) for i,j in zip(left,right))))
    return records


def certificate(g, edge, res):
    after = set(res["matching"])
    assert after <= g.edges - {edge} and len(after) == res["size"]
    assert all(len({e[s] for e in after}) == len(after) for s in (0,1))
    path = res["path"]
    if res["loss"]:
        assert res["loss"] == 1 and res["cost"] is None and not path
        c = res["cover"]
        assert all(i in c["left"] or j in c["right"] for i,j in g.edges - {edge})
        assert len(c["left"]) + len(c["right"]) == len(after)
        return
    assert res["cost"] == len(g.baseline - after) and res["cover"] is None
    start = g.baseline - {edge}
    assert after == (start ^ set(path))
    if not path:
        assert edge not in g.baseline
        return
    assert edge in g.baseline and len(path) % 2 == 1
    assert path[0][0] not in dict(start) and path[-1][1] not in {j for i,j in start}
    vertices = [("L", path[0][0])]
    for k,(i,j) in enumerate(path):
        assert (i,j) in g.edges - {edge} and ((i,j) in start) == bool(k%2)
        assert vertices[-1] == (("R",j) if k%2 else ("L",i))
        vertices.append(("L",i) if k%2 else ("R",j))
    assert len(set(vertices)) == len(vertices)


def check_baseline(g, base_mask, opt, m):
    for e in g.edges:
        bit = 1 << (m*e[0]+e[1])
        survivors = [a for a in opt if not a & bit]
        r = g.delete(e)
        assert r["loss"] == int(not survivors)
        if survivors:
            assert r["cost"] == min((base_mask & ~a).bit_count() for a in survivors)
        certificate(g,e,r)
    return len(g.edges)


def exhaustive(maxdim):
    graphs = checks = baselines = 0
    for n,m in itertools.product(range(maxdim+1), repeat=2):
        all_edges = list(itertools.product(range(n),range(m)))
        options = possible_matchings(n,m)
        left, right = [f"L{i}" for i in range(n)], [f"R{j}" for j in range(m)]
        for mask in range(1 << (n*m)):
            opt, best = [], -1
            for k,candidate in options:
                if k < best:
                    break
                if mask & candidate == candidate:
                    best = k
                    opt.append(candidate)
            edges = [e for i,e in enumerate(all_edges) if mask & (1<<i)]
            g = Graph(left,right,edges)
            assert len(g.baseline) == best
            chosen = sum(1 << (i*m+j) for i,j in g.baseline)
            assert chosen in opt
            for base in (opt if max(n,m) <= 3 else [chosen]):
                g.baseline = {e for x,e in enumerate(all_edges) if base & (1<<x)}
                checks += check_baseline(g,base,opt,m)
                baselines += 1
            graphs += 1
    return graphs,baselines,checks


def boundaries():
    spare = Graph.from_json(json.loads((ROOT/"examples/spare.json").read_text()))
    assert spare.delete((0,0))["path"] == [(2,0)]
    transposed = Graph(spare.right,spare.left,[(j,i) for i,j in spare.edges],[(j,i) for i,j in spare.baseline])
    assert transposed.delete((0,0))["path"] == [(0,2)]
    labels = ["0","1"]
    one = Graph(labels,labels,[(0,0),(1,0)])
    two = Graph(labels,labels,[(0,0),(1,0),(1,1)])
    assert [sum(g.delete(e)["loss"] for e in g.edges) for g in (one,two)] == [0,2]
    names = ["0","1","2"]
    edges = [(0,0),(0,1),(0,2),(1,0),(1,1),(2,0),(2,2)]
    a = Graph(names,names,edges,[(0,0),(1,1),(2,2)])
    b = Graph(names,names,edges,[(0,2),(1,1),(2,0)])
    assert [g.delete((1,1))["cost"] for g in (a,b)] == [2,3]
    assert [a.delete(e)["loss"] for e in edges] == [b.delete(e)["loss"] for e in edges]
    for doc in ({}, {"left":[],"right":[],"edges":[[0,0]]},
                {"left":labels,"right":labels,"edges":[[0,0],[0,0]]},
                {"left":labels,"right":labels,"edges":[[False,0]]},
                {"left":labels,"right":labels,"edges":[[0,0]],"baseline":[]},
                {"left":labels,"right":labels,"edges":[[0,0],[0,1]],"baseline":[[0,0],[0,1]]}):
        try:
            Graph.from_json(doc)
        except Invalid:
            continue
        raise AssertionError(doc)
    rl, rr = [2,0,1],[1,2,0]
    def ren(e): return (rl[e[0]],rr[e[1]])
    other = Graph(spare.left,spare.right,[ren(e) for e in spare.edges],[ren(e) for e in spare.baseline])
    for e in spare.edges:
        assert all(spare.delete(e)[s] == other.delete(ren(e))[s] for s in ("loss","cost"))


def cli():
    cmd = [sys.executable,str(ROOT/"matching.py"),str(ROOT/"examples/shift.json")]
    r = json.loads(subprocess.check_output(cmd+["--edge","0","0"]))
    assert r["cost"] == 3 and r["size"] == 6
    bad = subprocess.run(cmd+["--edge","0","5"],capture_output=True,text=True)
    assert bad.returncode == 2 and "输入错误" in bad.stderr and "Traceback" not in bad.stderr


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick",action="store_true",help="枚举范围缩为每侧 0–3 点。")
    args = parser.parse_args()
    boundaries()
    base, trained = costs(example(False)), costs(example(True))
    assert list(base.values()) == [2,2,None,None] and list(trained.values()) == [2,2,3,3]
    paired = pair(base,trained)
    assert (paired["baseline_n"],paired["reroutable_before"],paired["reroutable_after"],
            paired["continuing_cost_before"],paired["continuing_cost_after"],
            paired["new_n"],paired["new_cost_after"]) == (4,2,4,4,4,2,6)
    assert pair({(0,0):None},{(0,0):None})["new_cost_after"] is None
    cli()
    print("CLI, malformed inputs, isolated vertices, asymmetric paths, baseline costs, changing optimum, relabelling: PASS",flush=True)
    dim = 3 if args.quick else 4
    print(f"0..{dim} each side: %d graphs, %d baselines, %d deletion certificates verified" % exhaustive(dim),flush=True)
    with TemporaryDirectory() as d:
        out = Path(d)/"seeds.csv"
        structure_out = Path(d)/"structure.csv"
        write_structure(structure_out)
        assert structure_out.read_bytes() == (ROOT/"evidence/structure.csv").read_bytes()
        print("24 structural deletions checked against perfect-matching enumeration; ring 6, pairs 2")
        paired_out = Path(d)/"cohorts.csv"
        write_cohorts(paired_out)
        assert paired_out.read_bytes() == (ROOT/"evidence/cohorts.csv").read_bytes()
        print("240 paired transitions reproduced; four-person selection-effect example verified")
        rows,checks = run(out)
        assert out.read_bytes() == (ROOT/"evidence/seeds.csv").read_bytes()
        print(f"{rows} instances, {checks} paired cold deletions, seeds.csv reproduced byte-for-byte")
