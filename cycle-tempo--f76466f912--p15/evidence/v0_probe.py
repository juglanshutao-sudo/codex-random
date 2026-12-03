"""Finite-horizon sanity checks before building the exact solver."""
from fractions import Fraction


def walk_table(n, edges):
    rows = [[0] + [None] * (n - 1)]
    for step in range(n):
        nxt = [None] * n
        for u, v, w in edges:
            if rows[-1][u] is not None:
                candidate = rows[-1][u] + w
                if nxt[v] is None or candidate > nxt[v]:
                    nxt[v] = candidate
        rows.append(nxt)
    return rows


def karp(rows):
    n = len(rows) - 1
    return max(min(Fraction(last - rows[k][v], n-k)
                   for k in range(n) if rows[k][v] is not None)
               for v, last in enumerate(rows[-1]) if last is not None)


ring = [(0, 1, 4), (1, 2, -1), (2, 0, 5)]
rows = walk_table(3, ring)
print("period-3 exact-length rows:", rows)
print("Karp mean:", karp(rows), "; one lap:", Fraction(4-1+5, 3))
# A burst from startup can mask the actual limiting loop.
burst = [(0, 0, 3), (0, 1, 20), (1, 1, 5), (1, 0, -30)]
rows = walk_table(2, burst)
heuristic = Fraction(max(x for x in rows[-1] if x is not None), 2)
oracle = max(Fraction(3), Fraction(5), Fraction(20-30, 2))
print("two-step horizon:", heuristic, "; simple cycles:", oracle, "; Karp:", karp(rows))
assert heuristic != oracle and karp(rows) == oracle
print("EXPECTED FAILURE reproduced: transient path average is not the limiting period")
