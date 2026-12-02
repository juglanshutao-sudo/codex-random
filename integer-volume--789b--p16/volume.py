"""Produce an integer determinant and a portable CRT transcript."""
import argparse
import math
import sys
from pathlib import Path
from documents import digest, matrix_from, require, write_json


def primes(small=False):
    """The fixed word-prime and tutorial schedules each enumerate distinct primes."""
    start = 2 if small else 1_000_000_007
    if start == 2:
        yield 2
        start = 3
    for p in range(start, 2**31, 2):
        if all(p % d for d in range(3, math.isqrt(p) + 1, 2)):
            yield p


def bound(rows):
    def square_norm_product(lines):
        return math.prod(sum(x*x for x in line) for line in lines)
    return math.isqrt(min(square_norm_product(rows), square_norm_product(zip(*rows))))


def residue(rows, p):
    a = [[x % p for x in row] for row in rows]
    det = 1
    for k in range(len(a)):
        pivot = next((i for i in range(k, len(a)) if a[i][k]), None)
        if pivot is None:
            return 0
        if pivot != k:
            a[k], a[pivot] = a[pivot], a[k]
            det = -det
        top = a[k]
        det = det * top[k] % p
        inv = pow(top[k], -1, p)
        for i in range(k+1, len(a)):
            row = a[i]
            if row[k]:
                multiplier = row[k] * inv % p
                for j in range(k+1, len(a)):
                    row[j] = (row[j] - multiplier * top[j]) % p
                row[k] = 0
    return det


def solve(rows, small=False):
    limit = bound(rows)
    modulus, x = 1, 0
    steps = []
    for p in primes(small):
        if modulus > 2*limit:
            break
        r = residue(rows, p)
        steps.append([p, r])
        x += modulus * (((r-x)*pow(modulus, -1, p)) % p)
        modulus *= p
    require(modulus > 2*limit, "prime schedule exhausted before uniqueness")
    signed = x-modulus if 2*x > modulus else x
    require(abs(signed) <= limit, "CRT result outside Hadamard bound")
    return {"format": "integer-volume/1", "matrix_sha256": digest(rows),
            "dimension": len(rows), "hadamard_bound": str(limit), "prime_residues": steps,
            "modulus": str(modulus), "determinant": str(signed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", help="UTF-8 JSON square array")
    parser.add_argument("-o", "--output", help="atomically save JSON certificate (default stdout)")
    parser.add_argument("--small-primes", action="store_true", help="begin at 2 for a hand-worked trace")
    args = parser.parse_args()
    if args.output:
        require(Path(args.output).resolve() != Path(args.matrix).resolve(),
                "output would replace the input matrix")
    write_json(args.output, solve(matrix_from(args.matrix), args.small_primes))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"volume: {error}")
