"""Producer of gaussian-factor/1 certificates. All arithmetic is integral."""
from collections import Counter

MAX_NORM = 10**12


def norm(z):
    return z[0]**2 + z[1]**2


def multiply(z, w):
    a, b = z
    c, d = w
    return a*c-b*d, a*d+b*c


def rotation(z):
    for unit in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        rotated = multiply(unit, z)
        if rotated[0] > 0 and rotated[1] >= 0:
            return unit, rotated
    raise ValueError("零没有规范伴随元。")


def canonical(z):
    return rotation(z)[1]


def rational_factors(n):
    factors = Counter()
    d = 2
    while d*d <= n:
        while n % d == 0:
            factors[d] += 1
            n //= d
        d = 3 if d == 2 else d + 2
    if n > 1:
        factors[n] += 1
    return factors


def split_prime(p):
    base = 2
    while pow(base, (p - 1) // 2, p) != p - 1:
        base += 1
    t = pow(base, (p - 1) // 4, p)
    a, b = (p, 0), (t, 1)
    divisions = []
    while b != (0, 0):
        x, y = a
        c, d = b
        n = norm(b)
        # Nearest integer coordinate, with ties toward positive infinity.
        u = (2*(x*c+y*d) + n) // (2*n)
        v = (2*(y*c-x*d) + n) // (2*n)
        divisions.append([u, v])
        a, b = b, (x-u*c+v*d, y-u*d-v*c)
    return canonical(a), {"sqrt_minus_one": t, "euclid_quotients": divisions}


def exact_quotient(z, divisor):
    x, y = z
    a, b = divisor
    n = norm(divisor)
    u, r = divmod(x*a+y*b, n)
    v, s = divmod(y*a-x*b, n)
    if r or s:
        return None
    return u, v


def factor(a, b):
    n = norm((a, b))
    if n == 0:
        raise ValueError("零没有有限的高斯素因子分解。")
    if n > MAX_NORM:
        raise ValueError(f"范数超过支持上限 {MAX_NORM}。")
    rational = []
    candidates = []
    for p, exponent in rational_factors(n).items():
        record = {"p": p, "exponent": exponent}
        if p == 2:
            candidates.append((1, 1))
        elif p % 4 == 3:
            candidates.append((p, 0))
        else:
            prime, witness = split_prime(p)
            candidates.extend((prime, canonical((prime[0], -prime[1]))))
            record.update(witness)
        rational.append(record)
    current = (a, b)
    factors = []
    for prime in sorted(candidates, key=lambda z: (norm(z), *z)):
        chain = []
        while (quotient := exact_quotient(current, prime)) is not None:
            chain.append(list(quotient))
            current = quotient
        if chain:
            factors.append({"prime": list(prime), "exponent": len(chain), "quotients": chain})
    if norm(current) != 1:
        raise ArithmeticError("分解没有到达单位。")
    return {"format": "gaussian-factor/1", "input": [a, b], "norm": n, "rational": rational,
            "unit": list(current), "factors": factors}
