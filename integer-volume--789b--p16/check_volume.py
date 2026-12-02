"""Verify a saved determinant transcript against a separately supplied matrix."""
import argparse
import json
import math
import sys
from documents import DECIMAL, digest, matrix_from, read_json, require


def bareiss(rows):
    """Fraction-free integer elimination; pivot by column swaps, unlike the producer."""
    if not rows:
        return 1
    a = [r.copy() for r in rows]
    previous, sign = 1, 1
    for k in range(len(a)-1):
        if not a[k][k]:
            pivot = next((j for j in range(k+1, len(a)) if a[k][j]), None)
            if pivot is None:
                return 0
            for row in a:
                row[k], row[pivot] = row[pivot], row[k]
            sign = -sign
        for i in range(k+1, len(a)):
            for j in range(k+1, len(a)):
                numerator = a[k][k]*a[i][j] - a[i][k]*a[k][j]
                a[i][j], remainder = divmod(numerator, previous)
                require(remainder == 0, "Bareiss division was not exact")
            a[i][k] = 0
        previous = a[k][k]
    return sign*a[-1][-1]


def exact_bound(rows):
    row_sq = col_sq = 1
    for i in range(len(rows)):
        row_sq *= sum(rows[i][j]**2 for j in range(len(rows)))
        col_sq *= sum(rows[j][i]**2 for j in range(len(rows)))
    return min(math.isqrt(row_sq), math.isqrt(col_sq))


def check(rows, proof):
    keys = {"format", "dimension", "matrix_sha256", "prime_residues",
            "modulus", "hadamard_bound", "determinant"}
    require(type(proof) is dict and proof.keys() == keys, "incorrect certificate fields")
    require(proof["format"] == "integer-volume/1", "unknown format")
    require(type(proof["dimension"]) is int and proof["dimension"] == len(rows), "dimension mismatch")
    require(proof["matrix_sha256"] == digest(rows), "matrix fingerprint mismatch")
    for field in ("hadamard_bound", "modulus", "determinant"):
        value = proof[field]
        require(type(value) is str and len(value) <= 42_000 and DECIMAL.fullmatch(value),
                f"invalid canonical decimal {field}")
    limit, modulus, det = map(int, (proof["hadamard_bound"], proof["modulus"], proof["determinant"]))
    require(limit == exact_bound(rows), "Hadamard bound mismatch")
    require(abs(det) <= limit, "determinant outside interval")
    require(type(proof["prime_residues"]) is list, "invalid prime-residue list")
    actual = bareiss(rows)
    product, used = 1, set()
    for i, pair in enumerate(proof["prime_residues"]):
        require(type(pair) is list and len(pair) == 2, f"invalid pair at index {i}")
        p, r = pair
        require(type(p) is int and 2 <= p < 2**31 and p not in used, f"invalid or duplicate prime at {i}")
        require(all(p % q for q in range(2, math.isqrt(p)+1)), f"composite modulus at {i}")
        require(type(r) is int and 0 <= r < p and actual % p == r and det % p == r,
                f"incorrect residue at index {i}")
        used.add(p)
        product *= p
    require(product == modulus, "modulus product mismatch")
    require(product > 2*limit, "insufficient modulus for signed uniqueness")
    require(actual == det, "Bareiss determinant mismatch")
    return {"verified": True, "method": "integer Bareiss with column pivoting",
            "dimension": len(rows), "primes": len(used), "determinant": str(det)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix")
    parser.add_argument("certificate")
    args = parser.parse_args()
    print(json.dumps(check(matrix_from(args.matrix), read_json(args.certificate)), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"check_volume: {error}")
