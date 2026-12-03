"""Independent, deliberately small feasibility oracle."""
from itertools import combinations
from json import dumps


def solve(n, a):
    if n % len(a):
        return []
    out = []
    for rest in combinations(range(1, n), n // len(a) - 1):
        b = (0,) + rest
        hits = {(x + y) % n for x in a for y in b}
        if len(hits) == n:
            out.append(b)
    return out


if __name__ == '__main__':
    cases = [(12,[0,1,5],1),(12,[0,1,4],0),(12,[0,2,4],3),(16,[0,1,4,5],2)]
    for n, a, count in cases:
        solutions = solve(n, a)
        assert len(solutions) == count
        print(dumps(dict(n=n, motif=a, anchored=solutions)))
