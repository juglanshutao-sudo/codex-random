"""Standalone preflight: two independent exact remainders and reference precision."""
from fractions import Fraction as F

for q in map(F, ["1/5", "1/3", "4/5"]):
    for n in [1, 2, 4, 8, 16, 32, 64]:
        row = [q**j for j in range(n)]
        ordinary = sum((-1)**j * a for j, a in enumerate(row))
        transformed = F(0)
        for k in range(n):
            transformed += row[0] / 2**(k + 1)
            row = [a - b for a, b in zip(row, row[1:])]
        truth = 1 / (1 + q)
        assert truth - ordinary == (-q)**n / (1 + q)
        assert truth - transformed == ((1-q)/2)**n / (1+q)
        print(q, n, "signed remainders match")
truth = F(5, 9)
binary = float(truth)
print("double vs double", binary - float(truth), "vs exact", F(binary) - truth)
assert binary - float(truth) == 0 and F(binary) != truth
