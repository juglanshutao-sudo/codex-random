"""Extract exact cyclotomic factors in a closed range of orders over Z[x]."""
import argparse
from functools import cache
import json
from math import isqrt
from protocol import read, request


def monic_quotient(dividend, divisor):
    """Return an integer quotient if divisible, else None (ascending coefficients)."""
    degree = len(divisor) - 1
    if len(dividend) <= degree:
        return None
    rem = dividend.copy()
    quotient = [0] * (len(dividend) - degree)
    terms = [(i, c) for i, c in enumerate(divisor[:-1]) if c]
    for j in reversed(range(len(quotient))):
        lead = rem[j + degree]
        if lead:
            quotient[j] = lead
            for i, c in terms:
                rem[j + i] -= lead * c
    return None if any(rem[:degree]) else quotient


def radical(n):
    """Product of the distinct primes that divide n."""
    result, p = 1, 2
    while p * p <= n:
        if n % p == 0:
            result *= p
            while n % p == 0:
                n //= p
        p += 1
    return result * n


def divisors_below(n):
    divs = []
    for d in range(1, isqrt(n) + 1):
        if n % d == 0:
            divs.append(d)
            other = n // d
            if d != other:
                divs.append(other)
    return sorted(d for d in divs if d < n)


def order_bound(degree):
    """Bound n from phi(n) <= degree, then tighten n/phi(n) using primorials."""
    ceiling = 2 * degree * degree
    numerator = denominator = 1
    p = 2
    while numerator * p <= ceiling:
        if all(p % d for d in range(2, isqrt(p) + 1)):
            numerator *= p
            denominator *= p - 1
        p += 1
    return min(ceiling, degree * numerator // denominator)


def totients(end):
    phi = list(range(end + 1))
    for p in range(2, end + 1):
        if phi[p] == p:
            for j in range(p, end + 1, p):
                phi[j] -= phi[j] // p
    return phi


def factor(spec):
    original, (low, high) = request(spec)
    shift = next(i for i, c in enumerate(original) if c)
    cofactor = original[shift:]

    @cache
    def cyclotomic(n):
        base = radical(n)
        if base != n:
            # Phi_n(x) = Phi_rad(n)(x^(n/rad(n))).
            inner = cyclotomic(base)
            step = n // base
            spaced = [0] * ((len(inner) - 1) * step + 1)
            spaced[::step] = inner
            return spaced
        current = [-1] + [0] * (n - 1) + [1]
        for d in divisors_below(n):
            current = monic_quotient(current, cyclotomic(d))
            if current is None:
                raise ArithmeticError("cyclotomic divisor identity failed")
        return current

    factors = []
    end = min(high, order_bound(len(cofactor) - 1))
    # A dominant term cannot be cancelled at any |z|=1.
    weight = sum(abs(c) for c in cofactor)
    if low <= end and 2 * max(map(abs, cofactor)) <= weight:
        degrees = totients(end)
        for n in range(low, end + 1):
            if degrees[n] >= len(cofactor):
                continue
            phi = cyclotomic(n)
            multiplicity = 0
            while (q := monic_quotient(cofactor, phi)) is not None:
                cofactor = q
                multiplicity += 1
            if multiplicity:
                factors.append({"order": n, "multiplicity": multiplicity,
                                "coefficients": list(map(str, phi))})
            if len(cofactor) == 1:
                break
    return {"format": "unity-factors/1", "orders": [low, high],
            "factors": factors, "cofactor": ["0"] * shift + list(map(str, cofactor))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", help="JSON request path, or - for stdin")
    args = parser.parse_args()
    try:
        print(json.dumps(factor(read(args.request)), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    main()
