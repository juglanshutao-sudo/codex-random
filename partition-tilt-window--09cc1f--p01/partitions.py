"""Counting, certified probabilities, and unranking for unordered integer partitions."""
from fractions import Fraction
from math import prod


def counts(n, k):
    """Row j, column s counts partitions of s using parts up to j."""
    rows = [[1] + [0] * n]
    for j in range(1, k + 1):
        row = rows[-1].copy()
        for s in range(j, n + 1):
            row[s] += row[s - j]
        rows.append(row)
    return rows


def unrank(rows, s, rank):
    """Descending largest-part blocks form consecutive rank intervals."""
    k = len(rows) - 1
    if not 0 <= rank < rows[k][s]:
        raise ValueError("rank outside count")
    parts = []
    while s:
        lo, hi = 1, min(k, s)
        while lo < hi:
            mid = (lo + hi) // 2
            if rows[mid][s] > rank:
                hi = mid
            else:
                lo = mid + 1
        k = lo
        parts.append(k)
        rank -= rows[k - 1][s]
        s -= k
    return parts[::-1]


def integer_weights(last_row, q):
    """Scale all a_k(r) q^r by q.denominator^n before maximizing."""
    n = len(last_row) - 1
    return [a * q.numerator**r * q.denominator**(n - r)
            for r, a in enumerate(last_row)]


def whole_count(n):
    """One-dimensional DP used only in theory reporting."""
    row = [1] + [0] * n
    for j in range(1, n + 1):
        for s in range(j, n + 1):
            row[s] += row[s - j]
    return row[n]


def acceptance(n, k, q):
    q = Fraction(q)
    last = counts(n, k)[-1]
    maximum = Fraction(max(integer_weights(last, q)), q.denominator**n)
    normalizer = prod((1 - q**j for j in range(k + 1, n + 1)), start=Fraction(1))
    return whole_count(n) * q**n * normalizer / maximum
