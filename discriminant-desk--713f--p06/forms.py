"""Exact proper Gauss reduction of positive definite integral binary forms."""
from math import gcd, isqrt


def discriminant(form):
    a, b, c = form
    return b * b - 4 * a * c


def reduce_form(form):
    """Return (reduced, M) with reduced(x,y) = form(M (x,y)^t)."""
    a, b, c = form
    if a <= 0 or discriminant(form) >= 0:
        raise ValueError("需要正定型，即 a > 0 且 b² − 4ac < 0")

    p, q, r, s = 1, 0, 0, 1
    while True:
        # Pick the translate with -a < b <= a (the half-open end matters).
        k = (a - b) // (2 * a)
        if k:
            c += k * (b + a * k)
            b += 2 * a * k
            q, s = q + k * p, s + k * r
        if a < c or (a == c and b >= 0):
            return (a, b, c), ((p, q), (r, s))
        # Right-multiply by [[0,-1],[1,0]]. Strict swaps decrease a.
        a, b, c = c, -b, a
        p, q, r, s = q, -p, s, -r


def classes(d):
    """Enumerate primitive reduced representatives in lexicographic order."""
    if d >= 0 or d % 4 not in (0, 1):
        raise ValueError("判别式须为负整数，且模 4 余 0 或 1")
    found = []
    for a in range(1, isqrt(-d // 3) + 1):
        start = 1 - a
        for b in range(start + (d - start) % 2, a + 1, 2):
            c, rem = divmod(b * b - d, 4 * a)
            if rem == 0 and c >= a and (a != c or b >= 0) and gcd(a, b, c) == 1:
                found.append((a, b, c))
    return found
