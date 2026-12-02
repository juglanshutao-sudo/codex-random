"""V0 falsification experiment. Measure tree visits; compare to a flat oracle."""
import json
from array_archive import Archive, flatten, merge_roots
from oracle import oracle


def targets():
    n = 4096
    workloads = {
        "sparse": ([[23,4],[37,8]], [[23,6],[3508,7]]),
        "equal-rebuilt": ([[i,1] for i in range(n)], [[i,1] for i in range(n)]),
        "dense": ([[i,1] for i in range(n)], [[i,2] for i in range(n)])
    }
    for name, (l, r) in workloads.items():
        a = Archive(canonical=False)
        a.apply(dict(op="init", id="b", values=[0]*n))
        for key, edits in (("l",l),("r",r)):
            a.apply(dict(op="edit",id=key,parent="b",changes=edits))
        yield name, a, "b", "l", "r"


def main():
    for name, a, b, l, r in targets():
        roots = [a.roots[v] for v in (b,l,r)]
        expected, indices = oracle(*(flatten(x) for x in roots))
        pruned, full = [merge_roots(*roots,a.size,prune=enabled) for enabled in [True,False]]
        for result in (pruned, full):
            assert flatten(result.root) == expected
            assert [i for s in result.conflicts for i in range(s["start"],s["stop"])] == indices
        print(json.dumps(dict(workload=name, cells=a.size, oracle_cells=a.size,
                              pruned_visits=pruned.visits, full_visits=full.visits,
                              conflicts=len(indices), conflict_ranges=len(pruned.conflicts),
                              identity_decided_cells=pruned.skipped_cells, oracle_matches=True)))


if __name__ == "__main__":
    main()
