"""Verify a certificate against its original input using independent algebra."""
import argparse
from math import isqrt
from protocol import keys, polynomial, read, request


def admissible_orders(degree, low, high):
    """Enumerate factorizations of n with phi(n)<=degree via prime-power costs."""
    if degree < 1:
        return
    last = min(high, degree + 1)
    mask = bytearray([1]) * (last + 1)
    for p in range(2, isqrt(last) + 1):
        if mask[p]:
            for k in range(p * p, last + 1, p):
                mask[k] = 0
    primes = [p for p in range(2, last + 1) if mask[p]]

    def extend(n, phi, start, used):
        if n >= low:
            yield n, phi, used
        for i in range(start, len(primes)):
            p = primes[i]
            power_n = n * p
            cost = phi * (p - 1)
            if cost > degree or power_n > high:
                break
            while cost <= degree and power_n <= high:
                yield from extend(power_n, cost, i + 1, used + (p,))
                power_n *= p
                cost *= p

    yield from extend(1, 1, 0, ())


def mobius_polynomial(n, degree, primes):
    """Compute Phi_n via its truncated Möbius power-series product."""
    if n == 1:
        return [-1, 1]
    divisors = [(1, 1)]
    for p in primes:
        divisors += [(d * p, -sign) for d, sign in divisors]
    coeffs = [1] + [0] * degree
    for d, sign in divisors:
        step = n // d
        if sign == 1:  # multiply by 1-x^step, high to low
            for k in range(degree, step - 1, -1):
                coeffs[k] -= coeffs[k - step]
        else:  # divide by 1-x^step, low to high
            for k in range(step, degree + 1):
                coeffs[k] += coeffs[k - step]
    return coeffs


def residual_is_divisible(residual, phi):
    """Horner evaluation of residual in Z[t]/Phi(t)."""
    size = len(phi) - 1
    if len(residual) <= size:
        return False
    state = [0] * size
    for c in reversed(residual):
        top = state[-1]
        state = [c] + state[:-1]
        if top:
            for i in range(size):
                state[i] -= top * phi[i]
    return not any(state)


def multiply(a, b):
    product = [0] * (len(a) + len(b) - 1)
    for j, bj in enumerate(b):
        if bj:
            for i, ai in enumerate(a):
                product[i+j] += ai * bj
    return product


def validate(spec, cert):
    original, (low, high) = request(spec)
    keys(cert, ("format", "orders", "factors", "cofactor"))
    interval = cert["orders"]
    if (cert["format"] != "unity-factors/1" or type(interval) is not list
            or any(type(n) is not int for n in interval) or interval != [low, high]):
        raise ValueError("certificate format or order range disagrees with request")
    residual = polynomial(cert["cofactor"], canonical=True)
    if type(cert["factors"]) is not list:
        raise ValueError("factors must be an array")
    pending = {}
    previous = 0
    budget = len(original) - len(residual)
    if budget < 0:
        raise ValueError("cofactor degree exceeds input degree")
    for entry in cert["factors"]:
        keys(entry, ("order", "multiplicity", "coefficients"))
        n, m = entry["order"], entry["multiplicity"]
        if type(n) is not int or not low <= n <= high or n <= previous:
            raise ValueError("orders must be distinct, ascending and within the requested range")
        if type(m) is not int or m < 1:
            raise ValueError("multiplicity must be a positive integer")
        poly = polynomial(entry["coefficients"], canonical=True)
        if len(poly) < 2 or poly[-1] != 1:
            raise ValueError("listed factor must be monic and nonconstant")
        budget -= m * (len(poly) - 1)
        if budget < 0:
            raise ValueError("reported multiplicities exceed input degree")
        pending[n] = (m, poly)
        previous = n
    if budget:
        raise ValueError("product degree disagrees with input")
    product = residual
    distinct = roots = 0
    for n, degree, primes in admissible_orders(len(original) - 1, low, high):
        if n not in pending and degree >= len(residual):
            continue
        phi = mobius_polynomial(n, degree, primes)
        if n in pending:
            m, actual = pending.pop(n)
            if actual != phi:
                raise ValueError(f"listed coefficients disagree with Phi_{n}")
            for _ in range(m):
                product = multiply(product, phi)
            distinct += degree
            roots += m * degree
        if residual_is_divisible(residual, phi):
            raise ValueError(f"cofactor still contains Phi_{n}")
    if pending:
        raise ValueError("an order is impossible at this input degree")
    if product != original:
        raise ValueError("reconstructed product disagrees with input coefficients")
    return distinct, roots


def expression(coefficients):
    terms = []
    for power, text in reversed(list(enumerate(coefficients))):
        coefficient = int(text)
        if coefficient == 0:
            continue
        magnitude = str(abs(coefficient)) if power == 0 or abs(coefficient) != 1 else ""
        variable = "" if power == 0 else ("x" if power == 1 else f"x^{power}")
        sign = "-" if coefficient < 0 else "+"
        terms.extend([sign, magnitude + variable])
    first = ("-" if terms[0] == "-" else "") + terms[1]
    return " ".join([first] + terms[2:])


def explain(cert):
    low, high = cert["orders"]
    print(f"Orders {low} through {high}, inclusive")
    print(" order  distinct  multiplicity  factor")
    for entry in cert["factors"]:
        c = entry["coefficients"]
        print(f"{entry['order']:6}  {len(c)-1:8}  {entry['multiplicity']:12}  {expression(c)}")
    if not cert["factors"]:
        print("  (no roots of unity in the requested range)")
    print(f"Cofactor: {expression(cert['cofactor'])}")
    print("Outside this interval the cofactor may contain roots of other orders.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", help="original request path")
    parser.add_argument("certificate", help="certificate path, or - for stdin")
    parser.add_argument("--explain", action="store_true", help="print a verified table of root orders and factors")
    args = parser.parse_args()
    try:
        spec, cert = read(args.request), read(args.certificate)
        nt, total = validate(spec, cert)
        if args.explain:
            explain(cert)
        print(f"VERIFIED: {nt} distinct roots in range, {total} counted with multiplicity")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"verification failed: {exc}\n")


if __name__ == "__main__":
    main()
