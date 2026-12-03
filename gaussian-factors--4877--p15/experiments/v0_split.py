"""Risk experiment for modular-root Gaussian GCD. Python standard library only."""
from math import isqrt


def run(p):
    t = next(pow(x, (p - 1) // 4, p) for x in range(2, p)
             if pow(x, (p - 1) // 2, p) == p - 1)
    assert (t * t + 1) % p == 0
    a, b = (p, 0), (t, 1)
    norms = []
    while b != (0, 0):
        x, y = a
        c, d = b
        n = c*c + d*d
        u = (2*(x*c+y*d) + n) // (2*n)
        v = (2*(y*c-x*d) + n) // (2*n)
        r = x-u*c+v*d, y-u*d-v*c
        assert r[0]**2 + r[1]**2 < n
        norms.append(n)
        a, b = b, r
    pair = sorted(map(abs, a))
    enumerated = [(j, isqrt(p-j*j)) for j in range(1, isqrt(p//2)+1)
                  if isqrt(p-j*j)**2 == p-j*j]
    assert enumerated == [tuple(pair)] and pair[0] != pair[1]
    return t, pair, norms


if __name__ == '__main__':
    rows = []
    for prime in range(5, 5001, 4):
        if all(prime % d for d in range(2, isqrt(prime) + 1)):
            root, pair, chain = run(prime)
            rows.append((len(chain), prime))
            if prime in (5, 13, 97):
                print(f'p={prime} t={root} squares={pair} divisor_norms={chain}')
    print(f'matched={len(rows)} longest_chain_and_prime={max(rows)}')
