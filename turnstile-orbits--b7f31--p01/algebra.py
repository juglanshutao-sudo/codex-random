"""Exact non-enumerating orbit censuses for invertible 2×2 modular matrices."""
from itertools import product
from math import gcd, lcm


def factors(number):
    """Trial division is bounded by sqrt(N+1) for every call in local_order."""
    result = {}
    divisor = 2
    while divisor * divisor <= number:
        while number % divisor == 0:
            result[divisor] = result.get(divisor, 0) + 1
            number //= divisor
        divisor = 3 if divisor == 2 else divisor + 2
    if number > 1:
        result[number] = 1
    return result


def multiply(left, right, modulus):
    a, b, c, d = left
    e, f, g, h = right
    return ((a*e+b*g) % modulus, (a*f+b*h) % modulus,
            (c*e+d*g) % modulus, (c*f+d*h) % modulus)


def power(matrix, exponent, modulus):
    result = (1, 0, 0, 1)
    while exponent:
        if exponent % 2:
            result = multiply(result, matrix, modulus)
        matrix = multiply(matrix, matrix, modulus)
        exponent //= 2
    return result


def local_order(matrix, prime, exponent):
    modulus = prime**exponent
    # Every invertible matrix mod p lifts in p^(4(e-1)) ways to mod p^e.
    bound = prime**(4*(exponent-1)) * (prime**2-1) * (prime**2-prime)
    candidates = {prime} | factors(prime-1).keys() | factors(prime+1).keys()
    for divisor in sorted(candidates):
        while bound % divisor == 0 and power(matrix, bound//divisor, modulus) == (1,0,0,1):
            bound //= divisor
    return bound, candidates


def kernel_size(matrix, modulus):
    a, b, c, d = matrix
    first = gcd(a,b,c,d)
    if first == 0:
        return modulus**2
    second = abs(a*d-b*c) // first
    return gcd(first,modulus) * gcd(second,modulus)


def census(n, matrix):
    if not 2 <= n <= 1_000_000:
        raise ValueError("algebraic census requires 2 <= N <= 1000000")
    a,b,c,d = matrix
    if gcd(a*d-b*c,n) != 1:
        raise ValueError("determinant and N must be coprime for a permutation")
    locals_ = {}
    possible_primes = set()
    for p,e in factors(n).items():
        order, candidates = local_order(matrix,p,e)
        locals_[p**e] = order
        possible_primes.update(candidates)
    order = lcm(*locals_.values())
    # Factor only by the known divisors of the local group-size bounds.
    divisor_powers = []
    remainder = order
    for p in sorted(possible_primes):
        powers = [1]
        while remainder % p == 0:
            powers.append(powers[-1]*p)
            remainder //= p
        divisor_powers.append(powers)
    if remainder != 1:
        raise ArithmeticError("local order factorization incomplete")
    divisors = [1]
    for powers in divisor_powers:
        divisors = [a*b for a,b in product(divisors,powers)]
    exact_points = {}
    fixed_points = {}
    for t in sorted(divisors):
        a,b,c,d = power(matrix,t,n)
        fixed_points[t] = kernel_size((a-1,b,c,d-1),n)
        exact_points[t] = fixed_points[t] - sum(points for k,points in exact_points.items() if t%k == 0)
        if exact_points[t] < 0 or exact_points[t] % t:
            raise ArithmeticError("fixed-point inversion failed")
    if sum(exact_points.values()) != n*n:
        raise ArithmeticError("incomplete algebraic census")
    return {"N":n, "matrix":list(matrix), "points":n*n, "order":order,
            "prime_power_orders":locals_, "fixed_points":fixed_points,
            "spectrum":{t:k//t for t,k in exact_points.items() if k}}
