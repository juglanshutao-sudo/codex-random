"""Minimal V0. Integer ticks; compare optimal edit/time costs with enumeration."""
from itertools import product


def costs(ref, cand):
    table = {(0, 0): ((0, 0), 1)}
    for i in range(len(ref) + 1):
        for j in range(len(cand) + 1):
            if (i, j) == (0, 0):
                continue
            preds = []
            if i:
                preds.append((i - 1, j, 1, 0))
            if j:
                preds.append((i, j - 1, 1, 0))
            if i and j:
                a, b = ref[i-1], cand[j-1]
                preds.append((i-1, j-1, int(a[2] != b[2]), abs(a[0]-b[0])+abs(a[1]-b[1])))
            options = []
            for p, q, edits, time in preds:
                (e, t), count = table[p, q]
                options.append(((e+edits, t+time), count))
            optimum = min(cost for cost, _ in options)
            table[i, j] = optimum, sum(k for cost, k in options if cost == optimum)
    return table[len(ref), len(cand)]


def walks(n, m, i=0, j=0):
    if (i,j) == (n,m):
        yield ()
    if i < n:
        for rest in walks(n,m,i+1,j):
            yield ((i,None),)+rest
    if j < m:
        for rest in walks(n,m,i,j+1):
            yield ((None,j),)+rest
    if i < n and j < m:
        for rest in walks(n,m,i+1,j+1):
            yield ((i,j),)+rest


def oracle(ref, cand):
    scores = []
    for walk in walks(len(ref),len(cand)):
        pairs = [(ref[a],cand[b]) for a,b in walk if a is not None and b is not None]
        edits = len(walk)-len(pairs)+sum(a[2]!=b[2] for a,b in pairs)
        displacement = sum(abs(a[k]-b[k]) for a,b in pairs for k in (0,1))
        scores.append((edits, displacement))
    return min(scores), scores.count(min(scores))


if __name__ == '__main__':
    grids = [[(k*6//n,(k+1)*6//n,label) for k,label in enumerate(seq)]
             for n in (1,2,3) for seq in product('ab', repeat=n)]
    ties = 0
    for a,b in product(grids, repeat=2):
        result = costs(a,b)
        assert result == oracle(a,b)
        ties += result[1] > 1
    print(f'{len(grids)**2} exact cost/path-count comparisons passed; {ties} ambiguous cases.')
    a, b = [(0,3,'a'),(3,6,'a')], [(0,6,'a')]
    print('repeated phones against a single phone:', costs(a,b))
