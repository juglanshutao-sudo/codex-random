"""Small, independent V0 hand-probe. Coefficients are in ascending powers."""
from itertools import product


def conv(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, j in product(range(len(a)), range(len(b))):
        out[i+j] = (out[i+j] + a[i]*b[j]) % 8
    return out


def probe(c, a, n, verbose=False):
    q = [1] + [-v % 8 for v in c]
    p = conv(a, q)[:len(c)]
    while n:
        mirror = [v * (-1)**i for i, v in enumerate(q)]
        s, t = conv(p, mirror), conv(q, mirror)
        if verbose:
            print(n, "bit", n % 2, "P", p, "Q", q, "odd denominator", t[1::2])
        assert not any(t[1::2])
        p, q, n = s[n % 2::2], t[::2], n // 2
    return p[0]


print("asymmetric", probe([3, -2, 0, 4], [2, 5, -1, 3], 5, True))
print("trailing zeros", [probe([2, 0, 0], [7, 1, 5], n) for n in range(6)])
