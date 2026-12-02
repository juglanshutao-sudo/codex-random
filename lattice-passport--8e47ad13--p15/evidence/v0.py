"""Probe the signed two-column Bézout elimination in isolation."""
from math import gcd


def split(a, b):
    u, v, w, z = 1, 0, 0, 1
    m, n = a, b
    while n:
        q, r = divmod(m, n)
        m, n, u, v, w, z = n, r, w, z, u-q*w, v-q*z
    if m < 0:
        u, v, m = -u, -v, -m
    return u, v, -b // m, a // m


if __name__ == "__main__":
    checked = 0
    for a in range(-40, 41):
        for b in range(-40, 41):
            if a or b:
                u, v, w, z = split(a,b)
                assert (u*a+v*b, w*a+z*b, u*z-v*w) == (gcd(a,b), 0, 1)
                checked += 1
    print(f"{checked} signed nonzero pairs; gcd, zero, and determinant +1 verified")
