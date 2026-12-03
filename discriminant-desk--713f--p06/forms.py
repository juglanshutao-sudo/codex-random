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


def _primes_through(limit):
    sieve = bytearray([1]) * (limit + 1)
    for p in range(2, isqrt(limit) + 1):
        if sieve[p]:
            start = p * p
            sieve[start::p] = bytes((limit - start) // p + 1)
    return [p for p in range(2, limit + 1) if sieve[p]]


def _divisors(n, primes):
    divisors = [1]
    for prime in primes:
        if prime * prime > n:
            break
        if n % prime:
            continue
        previous = divisors.copy()
        power = 1
        while n % prime == 0:
            n //= prime
            power *= prime
            divisors.extend(d * power for d in previous)
    if n > 1:
        divisors += [d * n for d in divisors]
    return divisors


def classes(d):
    """Enumerate primitive reduced representatives in lexicographic order."""
    if d >= 0 or d % 4 not in (0, 1):
        raise ValueError("判别式须为负整数，且模 4 余 0 或 1")
    bound = isqrt(-d // 3)
    primes = _primes_through(isqrt((bound * bound - d) // 4))
    found = []
    for b in range(d % 2, bound + 1, 2):
        # ac = product. A factor pair with b <= a <= c is reduced.
        product = (b * b - d) // 4
        for a in _divisors(product, primes):
            if a < b or a * a > product:
                continue
            c = product // a
            if gcd(a, b, c) != 1:
                continue
            found.append((a, b, c))
            if 0 < b < a < c:
                found.append((a, -b, c))
    found.sort()
    return found
