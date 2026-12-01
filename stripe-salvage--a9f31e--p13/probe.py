"""Independent polynomial oracle for evaluating the decoder on every small basis."""
from itertools import combinations
from random import Random

from field import interpolate, combine


def oracle_mul(a, b):
    product = 0
    while b:
        if b & 1:
            product ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11D
        b >>= 1
    return product


def oracle_row(coeff, x):
    acc = bytearray(len(coeff[0]))
    for row in reversed(coeff):
        acc[:] = (oracle_mul(a, x) ^ b for a, b in zip(acc, row))
    return bytes(acc)


def run():
    rng = Random(431)
    bases = 0
    predicted = 0
    for k in range(1, 6):
        coefficients = [rng.randbytes(29) for _ in range(k)]
        for m in range(1, 4):
            n = k + m
            expected = [oracle_row(coefficients, x) for x in range(n)]
            for chosen in combinations(range(n), k):
                survivors = [expected[i] for i in chosen]
                for x in range(n):
                    row = interpolate(chosen, x)
                    if combine(row, survivors) != expected[x]:
                        raise AssertionError((k, m, chosen, x))
                    predicted += 1
                bases += 1
    print(f"k=1..5 m=1..3, exhaustive survivors: {bases}, verified rows: {predicted}")
    for nodes, x in [((0, 128, 254), 255), ((255, 1, 201), 0)]:
        coeff = [rng.randbytes(29) for _ in nodes]
        survivors = [oracle_row(coeff, i) for i in nodes]
        assert combine(interpolate(nodes, x), survivors) == oracle_row(coeff, x)
    print("boundary evaluation points 0/128/201/254/255: passed")


if __name__ == "__main__":
    run()
