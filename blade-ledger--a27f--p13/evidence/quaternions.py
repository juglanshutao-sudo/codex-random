"""Optional external product cross-check via Cl(0,2) ≅ Hamilton's quaternions."""
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

import sympy
from sympy import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blade_ledger import operate


def main():
    rng = random.Random(92107)
    for sample in range(192):
        terms = [[Fraction(rng.randrange(-100, 101), rng.randrange(1, 24))
                  for _ in range(4)] for _ in range(2)]
        left, right = [dict(enumerate(coeffs)) for coeffs in terms]
        result, _, _ = operate("gp", left, right, (-1, -1), False)
        qa, qb = [Quaternion(*(sympy.Rational(x.numerator, x.denominator) for x in t)) for t in terms]
        product = qa * qb
        reference = [Fraction(int(c.p), int(c.q)) for c in (product.a, product.b, product.c, product.d)]
        assert [result.get(i, 0) for i in range(4)] == reference, sample
    print(json.dumps({"engine": "sympy.Quaternion", "version": sympy.__version__, "seed": 92107,
                      "signature": [-1,-1], "exact_rational_products_passed": 192}))


if __name__ == "__main__":
    main()
