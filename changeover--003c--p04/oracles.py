"""Independent reference implementations for small and medium instances."""
from itertools import combinations


def enumeration(jobs, setup):
    ordered = sorted(jobs, key=lambda j: (j.start, j.end, j.id))
    best = 0
    for k in range(1, len(ordered) + 1):
        for path in combinations(ordered, k):
            if all(b.start >= a.end + setup[a.color][b.color] for a, b in zip(path, path[1:])):
                best = max(best, sum(j.value for j in path))
    return best


def all_pairs(jobs, setup):
    ordered = sorted(jobs, key=lambda j: (j.start, j.end, j.id))
    scores = []
    for k, j in enumerate(ordered):
        best = 0
        for i in range(k):
            p = ordered[i]
            if p.end + setup[p.color][j.color] <= j.start:
                best = max(best, scores[i])
        scores.append(best + j.value)
    return max(scores, default=0)
