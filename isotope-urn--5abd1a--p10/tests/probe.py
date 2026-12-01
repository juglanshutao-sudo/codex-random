"""V0: exact partial observations versus brute force on six tagged grains."""
from itertools import permutations
from collections import Counter, defaultdict
from math import isclose

def partial(counts, masks):
    weights = {tuple(counts): 1.0}
    for mask in masks:
        new = defaultdict(float)
        for rest, prob in weights.items():
            for i in mask:
                if rest[i]:
                    nxt = list(rest)
                    nxt[i] -= 1
                    new[tuple(nxt)] += prob * rest[i] / sum(rest)
        weights = new
    return sum(weights.values())

def brute(types, masks):
    cases = list(permutations(range(len(types)), len(masks)))
    return sum(all(types[v] in mask for v,mask in zip(seq,masks)) for seq in cases) / len(cases)

if __name__ == "__main__":
    groups = [(0,), (1,2), (2,), (0,1), (1,)]
    seqs = [(i,j,k) for i in groups for j in groups for k in groups]
    cases = 0
    for types in ((0,0,0,1,1,2),(0,1,1,2,2,2),(0,0,1,1,2,2)):
        for masks in seqs:
            got = partial([types.count(i) for i in range(3)], masks)
            assert isclose(got, brute(types,masks), abs_tol=1e-12)
            cases += 1
    print(f"PASS {cases} mixed-filter ordered likelihoods versus explicit labeled draws")
    print("Stop condition: exact within 1e-12 on all 375 cases, including late assay masks and exhausted colors.")
