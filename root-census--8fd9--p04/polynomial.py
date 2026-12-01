"""Dense ascending coefficients. The empty tuple is the zero polynomial."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass
class Work:
    evaluations: int = 0
    horner_steps: int = 0
    division_steps: int = 0
    chain_bits: int = 0


def poly(coeffs):
    result = list(map(F, coeffs))
    while result and result[-1] == 0:
        result.pop()
    return tuple(result)


def value(p, x, work):
    work.evaluations += 1
    work.horner_steps += max(0, len(p) - 1)
    acc = p[-1] if p else F(0)
    for c in reversed(p[:-1]):
        acc = acc * x + c
    return acc


def multiply(p, q):
    if not p or not q:
        return ()
    result = [F(0)] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            result[i + j] += a * b
    return poly(result)


def derivative(p):
    return poly(i * p[i] for i in range(1, len(p)))


def divide(p, q, work):
    if not q:
        raise ZeroDivisionError("zero polynomial divisor")
    quot = [F(0)] * max(0, len(p) - len(q) + 1)
    rem = list(p)
    while len(rem) >= len(q):
        work.division_steps += 1
        shift = len(rem) - len(q)
        coeff = rem[-1] / q[-1]
        quot[shift] = coeff
        for j, term in enumerate(q):
            rem[shift + j] -= coeff * term
        while rem and not rem[-1]:
            rem.pop()
    return poly(quot), tuple(rem)


def exact_div(p, q, work):
    quotient, remainder = divide(p, q, work)
    if remainder:
        raise ArithmeticError("expected an exact polynomial quotient")
    return quotient


def monic(p):
    return tuple(v / p[-1] for v in p)


def gcd(p, q, work):
    while q:
        _, rem = divide(p, q, work)
        p, q = q, rem
    return monic(p)


def square_free(p, work):
    """Return the radical and the monic factors with each multiplicity."""
    p = monic(p)
    shared = gcd(p, derivative(p), work)
    radical = exact_div(p, shared, work)
    left = radical
    multiplicity = 0
    factors = []
    while len(left) > 1:
        multiplicity += 1
        remaining = gcd(left, shared, work)
        factor = exact_div(left, remaining, work)
        if len(factor) > 1:
            factors.append((factor, multiplicity))
        left = remaining
        shared = exact_div(shared, remaining, work)
    return radical, factors


def bit_height(p):
    return max((max(abs(c.numerator).bit_length(), c.denominator.bit_length())
                for c in p), default=0)


def sturm(p, work):
    chain = [p]
    d = derivative(p)
    if d:
        chain.append(d)
        while True:
            _, remainder = divide(chain[-2], chain[-1], work)
            if not remainder:
                break
            chain.append(tuple(-c for c in remainder))
    work.chain_bits = max(work.chain_bits, *(bit_height(q) for q in chain))
    return tuple(chain)
