"""Replay a Gosper obstruction. No imports from the generating implementation."""
import json
import sys
from fractions import Fraction

import sympy as sp


def coefficients(obj, max_length):
    if not isinstance(obj, list) or not 1 <= len(obj) <= max_length:
        raise ValueError("invalid array length")
    result = []
    for item in obj:
        if not isinstance(item, str) or len(item) > 4096:
            raise ValueError("invalid coefficient")
        value = Fraction(item)
        result.append(sp.Rational(value.numerator, value.denominator))
    return result


def read_poly(obj, variable, max_length):
    values = coefficients(obj, max_length)
    return sp.Poly.from_list(values[::-1], variable, domain=sp.QQ)


def verify(proof):
    if proof["schema"] != "gosper-obstruction/1":
        raise ValueError("unknown schema")
    k, h = sp.symbols("k h")
    p, q = (read_poly(proof["ratio"][part], k, 13) for part in ("num", "den"))
    a, b = (read_poly(proof[key], k, 13) for key in ("A", "B"))
    c = read_poly(proof["C"], k, 65)
    if any(f.is_zero for f in (p,q,a,b,c)) or p*b*c != q*a*c.shift(1):
        return False
    # A common root of A(k), B(k+h) forces an integer root h of their resultant.
    # This tests all h >= 0, independently of the generator's irreducible-factor scan.
    resultant = sp.resultant(a.as_expr(), b.as_expr().subs(k,k+h), k)
    if not resultant:
        return False
    roots = sp.Poly(resultant, h, domain=sp.QQ).ground_roots()
    if any(shift.is_Integer and shift >= 0 for shift in roots):
        return False
    if a.gcd(c).degree() or b.gcd(c.shift(1)).degree():
        return False
    back = b.shift(-1)
    deg = max(a.degree(), back.degree())
    if a.degree() != back.degree() or a.LC() != back.LC():
        raw = [c.degree()-deg]
    else:
        raw = [c.degree()-deg+1]
        raw.append((back.nth(deg-1)-a.nth(deg-1))/a.LC() if deg else 0)
    degrees = sorted({int(x) for x in raw if x >= 0 and int(x) == x})
    if degrees != proof["candidate_degrees"]:
        return False
    if not degrees:
        return "left_null_witness" not in proof
    if max(degrees) > 64:
        return False
    witness = coefficients(proof["left_null_witness"], 78)

    def pairing(f):
        return sum(v*f.nth(i) for i, v in enumerate(witness))

    # A putative polynomial X of degree <= d is a combination of these monomials.
    # Dotting each image with y must give zero, whereas dotting C gives one.
    if pairing(c) != 1:
        return False
    for j in range(max(degrees)+1):
        monomial = sp.Poly(k**j, k, domain=sp.QQ)
        if pairing(a*monomial.shift(1) - back*monomial):
            return False
    return True


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python verify_no_solution.py REPORT.json")
    try:
        with open(sys.argv[1], encoding="utf-8") as stream:
            data = json.load(stream)
        valid = verify(data.get("obstruction", data))
    except (KeyError, TypeError, AttributeError, ValueError, OSError, ZeroDivisionError) as error:
        sys.exit(f"INVALID: {error}")
    print("VALID no rational multiplier" if valid else "INVALID obstruction")
    sys.exit(0 if valid else 1)
