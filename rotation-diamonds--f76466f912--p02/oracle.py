"""Independent factorial verifier. No rotation, proposal, or engine helpers."""
from itertools import permutations
from math import factorial


def blockers(case, matching):
    unhappy = []
    for l, preference in enumerate(case["left"]):
        for r in preference[:preference.index(matching[l])]:
            row = case["right"][r]
            if row.index(l) < row.index(matching.index(r)):
                unhappy.append((l, r))
    return unhappy


def verify(case, graph):
    n = len(case["left"])
    stable = [p for p in permutations(range(n)) if not blockers(case, p)]
    name = lambda p: "".join(str(j) for j in p)
    all_states = {name(p) for p in stable}
    if set(graph["states"]) != all_states:
        raise RuntimeError("stable set differs from permutation oracle")
    ranks = {name(p): tuple(row.index(j) for row,j in zip(case["left"],p)) for p in stable}
    lower = {a: {b for b in ranks if a != b and all(x<=y for x,y in zip(ranks[a],ranks[b]))}
             for a in ranks}
    covers = {(a,b) for a,dominated in lower.items() for b in dominated
              if not any(b in lower[c] for c in dominated)}
    if covers != {(e["source"], e["target"]) for e in graph["edges"]}:
        raise RuntimeError("cover graph differs from dominance oracle")
    return dict(bijections=factorial(n), stable=len(stable), covers=len(covers))
