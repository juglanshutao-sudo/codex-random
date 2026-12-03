"""Independent feasibility probe using only exact subset search and connectivity."""
from functools import lru_cache
from itertools import combinations


def probe(n, edges):
    nbr = [0] * n
    for a, b in edges:
        nbr[a] |= 1 << b
        nbr[b] |= 1 << a

    @lru_cache(None)
    def count(mask):
        if not mask:
            return 0
        v = (mask & -mask).bit_length() - 1
        rem = mask ^ (1 << v)
        best = count(rem)
        for w in range(n):
            if rem & nbr[v] & (1 << w):
                best = max(best, 1 + count(rem ^ (1 << w)))
        return best

    all_nodes = (1 << n) - 1
    k = count(all_nodes)
    d = {v for v in range(n) if count(all_nodes ^ (1 << v)) == k}
    x = {w for v in d for w in range(n) if nbr[v] & (1 << w)} - d
    todo = set(range(n)) - x
    odd = 0
    while todo:
        stack = [todo.pop()]
        size = 0
        while stack:
            v = stack.pop()
            size += 1
            new = {w for w in todo if nbr[v] & (1 << w)}
            stack.extend(new)
            todo -= new
        odd += size % 2
    assert 2 * k == n + len(x) - odd
    return k, sorted(d), sorted(x), odd


if __name__ == '__main__':
    cases = 0
    for size in range(6):
        pairs = list(combinations(range(size), 2))
        for code in range(1 << len(pairs)):
            probe(size, [p for i, p in enumerate(pairs) if code >> i & 1])
            cases += 1
    print('labeled graphs through n=5:', cases, 'equality failures: 0')
    print('four-leaf star (pairs, exposable, barrier, odd):',
          probe(5, [(0, i) for i in range(1, 5)]))
