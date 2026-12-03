"""Controlled structural contrast. An independent permutation oracle scores all edges."""
import argparse
import csv
from itertools import permutations
from pathlib import Path
from matching import Graph

KINDS = ("ring","pairs")
FIELDS = ("structure","employee","job","base_edge","size_after","changed_original",
          "path_edges","critical","full_matchings_before","full_matchings_after")


def graph_for(kind):
    extra = {"ring":(1,2,3,4,5,0),"pairs":(1,0,3,2,5,4)}[kind]
    base = [(i,i) for i in range(6)]
    return Graph([f"员工 {i+1}" for i in range(6)],[f"岗位 {j+1}" for j in range(6)],
                 base + list(enumerate(extra)),base)


def compare():
    for kind in KINDS:
        g = graph_for(kind)
        assert len(g.edges) == 12 and len(g.baseline) == 6
        assert all(sum(e[s]==i for e in g.edges)==2 for i in range(6) for s in (0,1))
        # Complete full-assignment search. Generate 6! mappings independently of graph traversal.
        full = [set(enumerate(p)) for p in permutations(range(6)) if set(enumerate(p)) <= g.edges]
        assert len(full) == (2 if kind=="ring" else 8)
        assert not set.intersection(*full)
        for i,j in sorted(g.edges):
            e = (i,j)
            remaining = [m for m in full if e not in m]
            cost = min(len(g.baseline - m) for m in remaining)
            result = g.delete(e)
            assert set(result["matching"]) in remaining and result["size"] == 6
            assert cost == result["cost"] and result["loss"] == 0
            in_base = int(e in g.baseline)
            expected = (6 if kind=="ring" else 2) if in_base else 0
            assert cost == expected and len(result["path"]) == (2*cost-1 if cost else 0)
            yield (kind,i,j,in_base,6,cost,len(result["path"]),0,len(full),len(remaining))


def write(path):
    with path.open("w",newline="",encoding="utf-8") as out:
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(compare())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("structure.csv"))
    args = parser.parse_args()
    write(args.out)
    print("24 deletions checked against all 720 permutations per graph; ring=6, pairs=2")
