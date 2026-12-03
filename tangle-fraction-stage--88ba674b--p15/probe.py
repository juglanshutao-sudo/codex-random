"""V0: compare the projective evaluator with direct matrix multiplication."""
from itertools import product
from math import gcd

from conway import move, untangle

M = {"SWAP": ((1, 1), (0, 1)), "ROTATE": ((0, -1), (1, 0))}
I = ((1, 0), (0, 1))


def multiply(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(2))
                       for j in range(2)) for i in range(2))


def trial():
    checked = 0
    for size in range(9):
        for word in product(M, repeat=size):
            mat, value = I, (0, 1)
            for c in word:
                mat, value = multiply(M[c], mat), move(value, c)
            p, q = mat[0][1], mat[1][1]
            a, b = value
            assert a*q == b*p and gcd(a, b) == 1 and (b > 0 or (a, b) == (1, 0))
            for c in untangle(value):
                mat = multiply(M[c], mat)
            assert mat[0][1] == 0
            checked += 1
    print(f"matrix words (length 0..8): {checked}; forward-only returns to zero: {checked}")
    for text in ["RR", "SSRS", "SSRSRSS"]:
        v, trace = (0, 1), [(0, 1)]
        for c in text:
            v = move(v, "SWAP" if c == "S" else "ROTATE")
            trace.append(v)
        print(f"{text}: {trace}")
    for faulty in [{"SWAP": ((1, -1), (0, 1))}, {"ROTATE": ((0, 1), (1, 0))}]:
        mat = I
        for c in ["SWAP", "SWAP", "ROTATE", "SWAP"]:
            mat = multiply(faulty.get(c, M[c]), mat)
        p, q = mat[0][1], mat[1][1]
        assert 2*p != q
        print(f"SSRS rejects {next(iter(faulty))} sign reversal: ({p},{q})")


if __name__ == "__main__":
    trial()
