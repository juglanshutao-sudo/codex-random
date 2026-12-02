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


def extract_content(rows):
    """Extract exact row gcds, then column gcds of the row-reduced matrix."""
    row_factors = [math.gcd(*row) or 1 for row in rows]
    reduced = [[x // d for x in row] for row, d in zip(rows, row_factors)]
    column_factors = [math.gcd(*col) or 1 for col in zip(*reduced)]
    if any(d != 1 for d in column_factors):
        reduced = [[x // d for x, d in zip(row, column_factors)] for row in reduced]
    return reduced, row_factors, column_factors


def reconstruct(rows, limit, small):
    schedule = primes(small)
    modulus, x = 1, 0
    steps = []
    while modulus <= 2*limit:
        p = next(schedule)
        r = residue(rows, p)
        steps.append([p, r])
        x += modulus * (((r-x)*pow(modulus, -1, p)) % p)
        modulus *= p
    signed = x-modulus if 2*x > modulus else x
    require(abs(signed) <= limit, "CRT result outside Hadamard bound")
    return signed, steps, modulus


def solve(rows, small=False, *, factor=True):
    limit = bound(rows)
    primitive = rows
    factorization = None
    multiplier = 1
    if factor and limit and rows:
        primitive, row_factors, column_factors = extract_content(rows)
        multiplier = math.prod(row_factors) * math.prod(column_factors)
    quotient_bound = bound(primitive) if multiplier != 1 else limit
    quotient, steps, modulus = reconstruct(primitive, quotient_bound, small)
    if multiplier != 1:
        factorization = {"row_divisors": [str(d) for d in row_factors],
                         "column_divisors": [str(d) for d in column_factors],
                         "quotient_bound": str(quotient_bound), "quotient": str(quotient),
                         "quotient_residues": [r for _, r in steps]}
        steps = [[p, multiplier*r % p] for p, r in steps]
    cert = {"format": "integer-volume/2" if factorization else "integer-volume/1",
            "matrix_sha256": digest(rows), "dimension": len(rows), "hadamard_bound": str(limit),
            "prime_residues": steps, "modulus": str(modulus), "determinant": str(multiplier*quotient)}
    if factorization:
        cert["factorization"] = factorization
    return cert


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", help="UTF-8 JSON square array")
    parser.add_argument("-o", "--output", help="atomically save JSON certificate (default stdout)")
    parser.add_argument("--small-primes", action="store_true", help="begin at 2 for a hand-worked trace")
    parser.add_argument("--direct", action="store_true", help="use the original matrix for every modular image")
    args = parser.parse_args()
    if args.output:
        require(Path(args.output).resolve() != Path(args.matrix).resolve(),
                "output would replace the input matrix")
    write_json(args.output, solve(matrix_from(args.matrix), args.small_primes, factor=not args.direct))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"volume: {error}")
