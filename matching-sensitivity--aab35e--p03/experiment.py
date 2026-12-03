"""Rebuild all per-seed results; compare each deletion with a cold Kuhn solve."""
import argparse
import csv
from pathlib import Path
from cases import nested

FRACTIONS = (0, .05, .12, .25, .5, 1)
FIELDS = ("left","right","family","seed","cross_level","added","edges","size","critical",
          "reroutable_assigned","cost_sum","cost_max","cold_checks")


def cold_size(g, removed):
    owner = [-1] * g.m
    def assign(i, seen):
        for j in g.adj[i]:
            if j in seen or (i, j) == removed:
                continue
            seen.add(j)
            if owner[j] == -1 or assign(owner[j], seen):
                owner[j] = i
                return True
        return False
    return sum(assign(i, set()) for i in range(g.n))


def sweep():
    for n, m in ((12, 12), (12, 10)):
        for family in ("random", "chain", "block"):
            for seed in range(8):
                previous = None
                for fraction in FRACTIONS:
                    added = round(fraction * (n*m - min(n, m)))
                    g = nested(n, m, family, seed, added)
                    critical, costs = set(), []
                    for e in sorted(g.edges):
                        result = g.delete(e)
                        if result["size"] != cold_size(g, e):
                            raise AssertionError((family, seed, fraction, e, "cold mismatch"))
                        if result["loss"]:
                            critical.add(e)
                        elif e in g.baseline:
                            costs.append(result["cost"])
                    if previous is not None and not critical <= previous:
                        raise AssertionError((family, seed, fraction, "critical set grew"))
                    previous = critical
                    yield (n,m,family,seed,fraction,added,len(g.edges),len(g.baseline),len(critical),
                           len(costs),sum(costs),max(costs, default=""),len(g.edges))


def run(out):
    rows = list(sweep())
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("w",newline="",encoding="utf-8") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    return len(rows), sum(row[-1] for row in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("evidence/seeds.csv"))
    args = parser.parse_args()
    rows, checks = run(args.out)
    print(f"{rows} graph instances; {checks} paired cold deletions; 0 mismatches")
