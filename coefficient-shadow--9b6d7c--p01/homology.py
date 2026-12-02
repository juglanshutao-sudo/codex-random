"""Exact homology of small, finite, free integral chain complexes."""
from itertools import combinations
from math import gcd, isqrt


MAX_COEFFICIENT_DIGITS = 2000
COEFFICIENT_BOUND = 10**MAX_COEFFICIENT_DIGITS


def validate_complex(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    cells = data.get("cells")
    if (not isinstance(cells, list) or not 1 <= len(cells) <= 9
            or any(type(n) is not int or not 0 <= n <= 7 for n in cells)):
        raise ValueError("cells must list 1 to 9 integers in 0..7")
    maps = data.get("boundaries")
    if not isinstance(maps, list) or len(maps) != len(cells) - 1:
        raise ValueError("supply one boundary for each positive degree")
    for i, matrix in enumerate(maps, 1):
        if (not isinstance(matrix, list) or len(matrix) != cells[i-1]
                or any(not isinstance(row, list) or len(row) != cells[i]
                       or any(type(v) is not int for v in row) for row in matrix)):
            raise ValueError(f"d{i} must be a {cells[i-1]} by {cells[i]} integer matrix")
        if any(abs(v) >= COEFFICIENT_BOUND for row in matrix for v in row):
            raise ValueError(f"d{i} coefficients may contain at most {MAX_COEFFICIENT_DIGITS} decimal digits")
        if i > 1:
            for a, row in enumerate(maps[i-2]):
                for b in range(cells[i]):
                    entry = sum(x * matrix[h][b] for h, x in enumerate(row))
                    if entry:
                        raise ValueError(f"d{i-1}*d{i} at [{a},{b}] is {entry}, expected 0")
    return cells, maps


def validate_primes(primes):
    if not primes or len(set(primes)) != len(primes):
        raise ValueError("provide at least one prime, without duplicates")
    for p in primes:
        if (type(p) is not int or not 2 <= p <= 65521
                or any(p % d == 0 for d in range(2, isqrt(p) + 1))):
            raise ValueError(f"{p!r} is not a supported prime in 2..65521")


def determinant(matrix):
    """Fraction-free Bareiss elimination with row swaps."""
    a = [row[:] for row in matrix]
    previous = sign = 1
    for col in range(len(a)-1):
        pivot_row = next((r for r in range(col, len(a)) if a[r][col]), None)
        if pivot_row is None:
            return 0
        if pivot_row != col:
            a[col], a[pivot_row] = a[pivot_row], a[col]
            sign = -sign
        pivot = a[col][col]
        for r in range(col+1, len(a)):
            for j in range(col+1, len(a)):
                a[r][j] = (pivot*a[r][j] - a[r][col]*a[col][j]) // previous
        previous = pivot
    return sign * a[-1][-1] if a else 1


def determinantal_divisors(matrix, columns):
    """Delta_j is the GCD of absolute j-minors; Delta_0 = 1."""
    divisors = [1]
    for size in range(1, min(len(matrix), columns)+1):
        common = 0
        for rows in combinations(matrix, size):
            for cols in combinations(range(columns), size):
                minor = [[row[c] for c in cols] for row in rows]
                common = gcd(common, determinant(minor))
                if common == 1:
                    break
            if common == 1:
                break
        if common == 0:
            break
        divisors.append(common)
    return divisors


def field_rank(matrix, columns, p):
    a = [[v % p for v in row] for row in matrix]
    rank = 0
    for col in range(columns):
        pivot = next((i for i in range(rank, len(a)) if a[i][col]), None)
        if pivot is None:
            continue
        a[rank], a[pivot] = a[pivot], a[rank]
        inv = pow(a[rank][col], -1, p)
        for i in range(rank+1, len(a)):
            factor = a[i][col] * inv % p
            for j in range(col, columns):
                a[i][j] = (a[i][j] - factor*a[rank][j]) % p
        rank += 1
    return rank


def analyze(data, primes):
    validate_primes(primes)
    cells, maps = validate_complex(data)
    # Include the zero map at each end. The ranks supply empty-matrix shapes.
    maps = [[], *maps, [[] for _ in range(cells[-1])]]
    columns = [*cells, 0]
    divisors = [determinantal_divisors(m, n) for m, n in zip(maps, columns)]
    factors = [[b//a for a, b in zip(ds, ds[1:])] for ds in divisors]
    rational_ranks = [len(f) for f in factors]
    integral = []
    for i, size in enumerate(cells):
        integral.append({
            "free_rank": size - rational_ranks[i] - rational_ranks[i+1],
            "torsion_orders": [x for x in factors[i+1] if x > 1],
        })
    fields = {}
    for p in primes:
        ranks = [field_rank(m, n, p) for m, n in zip(maps, columns)]
        terms = []
        previous = 0
        for i, size in enumerate(cells):
            group = integral[i]
            current = sum(order % p == 0 for order in group["torsion_orders"])
            observed = size-ranks[i]-ranks[i+1]
            predicted = group["free_rank"]+current+previous
            if predicted != observed:
                raise ArithmeticError(f"UCT mismatch in H{i} over F_{p}")
            terms.append({"dimension": observed, "free": group["free_rank"],
                          "tensor_torsion": current, "tor_below": previous})
            previous = current
        fields[str(p)] = {"boundary_ranks": ranks[1:-1], "homology": terms}
    return {"cells": cells, "integral": integral, "fields": fields,
            "boundaries": [{"degree": i, "rank_over_Q": rational_ranks[i],
                            "determinantal_divisors": divisors[i], "smith_factors": factors[i]}
                           for i in range(1, len(cells))]}


def moore(degree):
    return {"cells": [1, 1, 1], "boundaries": [[[0]], [[degree]]]}


def signature(result):
    return tuple(tuple(h["dimension"] for h in field["homology"])
                 for field in result["fields"].values())


def without_terminal_zeros(values, is_zero):
    values = list(values)
    while values and is_zero(values[-1]):
        values.pop()
    return tuple(values)


def compare(left, right):
    if set(left["fields"]) != set(right["fields"]):
        raise ValueError("compare requires the same observed primes")
    def dimensions(result, p):
        dims = (term["dimension"] for term in result["fields"][p]["homology"])
        return without_terminal_zeros(dims, lambda x: x == 0)
    field_equal = all(dimensions(left, p) == dimensions(right, p) for p in left["fields"])
    def zero_group(group):
        return not group["free_rank"] and not group["torsion_orders"]
    integral_equal = (without_terminal_zeros(left["integral"], zero_group) ==
                      without_terminal_zeros(right["integral"], zero_group))
    return field_equal, integral_equal
