"""Independent integer rank checker. Normalize each row by its gcd at every step."""
from functools import reduce
from math import gcd


def integer_rank(x):
    basis = {}
    for incoming in x:
        row = list(incoming)
        for j in sorted(basis):
            if row[j]:
                pivot = basis[j]
                row = [a*pivot[j] - b*row[j] for a,b in zip(row,pivot)]
                divisor = reduce(gcd, row, 0)
                if divisor:
                    row = [v//divisor for v in row]
        leading = next((i for i,v in enumerate(row) if v), None)
        if leading is not None:
            basis[leading] = row
    return len(basis)


def verify(x, terms, target, info):
    j = terms.index(target)
    rank = integer_rank(x)
    reduced = integer_rank([r[:j]+r[j+1:] for r in x])
    if rank != info["rank"] or (rank > reduced) != (target in info["estimable"]):
        raise AssertionError(f"integer oracle mismatch: {target}, {rank}, {reduced}")
    return reduced
