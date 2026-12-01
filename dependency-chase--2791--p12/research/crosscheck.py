"""Exhaustive binary three-attribute cross-check against set-relational semantics."""
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desk import analyze, replay


def subset(values):
    for size in range(len(values) + 1):
        yield from combinations(values, size)


def agrees(x, y, cols):
    return all(x[i] == y[i] for i in cols)


def satisfies(rows, dependencies):
    for a, b in combinations(rows, 2):
        if any(agrees(a, b, lhs) and a[rhs] != b[rhs] for lhs, rhs in dependencies):
            return False
    return True


def project(row, cols):
    return tuple(row[c] for c in cols)


def crosscheck():
    attrs = "ABC"
    indices = tuple(range(3))
    tuples = list(product(range(2), repeat=3))
    relations = list(subset(tuples))
    directed = [((a,), b) for a in indices for b in indices if a != b]
    parts_sets = [[(0,1),(1,2)], [(0,1),(0,2)], [(0,1),(1,2),(0,2)], [(0,), (1,), (2,)]]
    loss_tables = []
    for parts in parts_sets:
        flags = []
        for rel in relations:
            rel_set = set(rel)
            projections = [{project(row,p) for row in rel} for p in parts]
            flags.append(any(row not in rel_set and all(project(row,p) in proj
                                     for p,proj in zip(parts,projections)) for row in tuples))
        loss_tables.append(flags)
    sims = plans = 0
    verdicts = {}
    for fds in subset(directed):
        legal_ids = [i for i,rel in enumerate(relations) if satisfies(rel, fds)]
        legal_pairs = [r for i in legal_ids if len(r := relations[i]) == 2]
        empirical_keys = []
        for columns in subset(indices):
            if any(set(k) <= set(columns) for k in empirical_keys):
                continue
            if all(not agrees(a, b, columns) for a,b in legal_pairs):
                empirical_keys.append(columns)
        for parts, flags in zip(parts_sets, loss_tables):
            lossless = not any(flags[i] for i in legal_ids)
            local_fds = set()
            for part in parts:
                for lhs in subset(part):
                    for rhs in part:
                        if rhs not in lhs and all(satisfies(pair, [(lhs,rhs)]) for pair in legal_pairs):
                            local_fds.add((lhs,rhs))
            # An FD violation always has a two-row witness. On a pair only
            # equality vs. difference in each column matters, so binary suffices.
            preserved = all(satisfies(pair, fds) for pair in combinations(tuples, 2)
                            if satisfies(pair, local_fds))
            spec = dict(attributes=list(attrs),
                        fds=[dict(lhs=[attrs[i] for i in lhs], rhs=[attrs[rhs]]) for lhs,rhs in fds],
                        parts=[[attrs[i] for i in part] for part in parts],
                        queries=[[attrs[i] for i in x] for x in subset(indices)])
            result = analyze(spec)
            assert result["chase"]["lossless"] == lossless, (spec, lossless)
            assert result["preservation"]["preserved"] == preserved, (spec, preserved)
            assert {tuple(k) for k in result["keys"]} == {
                tuple(attrs[i] for i in cols) for cols in empirical_keys}, spec
            for q, lhs in zip(result["closures"], subset(indices)):
                semantic = [attr for i, attr in enumerate(attrs)
                            if all(satisfies(pair, [(lhs,i)]) for pair in legal_pairs)]
                assert q["result"] == semantic, (spec,q)
            for c, fd in zip(result["preservation"]["checks"], fds):
                if not c["ok"]:
                    assert satisfies(c["witness"], local_fds)
                    assert not satisfies(c["witness"], [fd])
            w = result["chase"]["counterexample"]
            if w:
                assert satisfies(w["rows"], fds)
                assert w["extra"] not in w["rows"]
                assert all(any(agrees(w["extra"], row, p) for row in w["rows"]) for p in parts)
            replay(spec, result)
            verdicts[(lossless,preserved)] = verdicts.get((lossless,preserved), 0) + 1
            plans += 1
            sims += len(legal_ids)
    print(f"binary schemas=3 attributes; domain=2; distinct relations={len(relations)}")
    print(f"FD sets=64; decompositions=4; plans={plans}; legal relation/plan pairs={sims}")
    print(f"lossless,preserved -> plan counts: {sorted(verdicts.items())}")
    print(f"verified {plans*8} query closures, {plans} key sets, both verdicts, witnesses and replay")
    return plans


if __name__ == "__main__":
    crosscheck()
