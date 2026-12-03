"""Independent coefficient oracle. No bit masks or wedge-based pullbacks."""
from fractions import Fraction as Q
from itertools import combinations


def determinant(rows):
    """Rational elimination with row exchanges, including the 0 by 0 case."""
    a = [list(map(Q, row)) for row in rows]
    value = Q(1)
    for col in range(len(a)):
        pivot = next((j for j in range(col, len(a)) if a[j][col]), None)
        if pivot is None:
            return Q(0)
        if pivot != col:
            a[pivot], a[col] = a[col], a[pivot]
            value = -value
        value *= a[col][col]
        for j in range(col + 1, len(a)):
            factor = a[j][col] / a[col][col]
            for k in range(col + 1, len(a)):
                a[j][k] -= factor * a[col][k]
    return value


def add_term(out, key, amount):
    out[key] = out.get(key, 0) + amount
    if not out[key]:
        del out[key]


def reorder(sequence):
    ordered = list(sequence)
    if len(set(ordered)) != len(ordered):
        return (), 0
    sign = 1
    for right in range(1, len(ordered)):
        pos = right
        while pos and ordered[pos] < ordered[pos - 1]:
            ordered[pos], ordered[pos - 1] = ordered[pos - 1], ordered[pos]
            pos -= 1
            sign = -sign
    return tuple(ordered), sign


def coefficients(book):
    values = {}
    for cell in book["cells"]:
        out = {}
        op = cell["op"]
        if op == "form":
            space = cell["space"]
            basis = book["spaces"][space]
            for q, names in cell["terms"]:
                key, sign = reorder(basis.index(k) for k in names)
                add_term(out, key, Q(q)*sign)
        elif op in ("add", "wedge"):
            space, left = values[cell["left"]]
            _, right = values[cell["right"]]
            if op == "add":
                out = left.copy()
                for k, q in right.items():
                    add_term(out, k, q)
            else:
                for k, q in left.items():
                    for j, v in right.items():
                        key, sign = reorder(k + j)
                        add_term(out, key, sign*q*v)
        else:
            space, form = values[cell["input"]]
            if op == "grade":
                out = {k: q for k, q in form.items() if len(k) == cell["degree"]}
            elif op == "pullback":
                spec = book["maps"][cell["map"]]
                space = spec["from"]
                dimension = len(book["spaces"][space])
                a = spec["matrix"]
                for rows, q in form.items():
                    for cols in combinations(range(dimension), len(rows)):
                        minor = determinant([[a[i][j] for j in cols] for i in rows])
                        add_term(out, cols, q*minor)
            else:
                raise ValueError(op)
        values[cell["id"]] = space, out
    return values


def check(book, report):
    expected = coefficients(book)
    for cell in report["cells"]:
        space, want = expected[cell["id"]]
        basis = book["spaces"][space]
        got = {tuple(basis.index(k) for k in names): Q(q) for q, names in cell["terms"]}
        if got != want or len(got) != len(cell["terms"]) or cell["space"] != space:
            raise ValueError(f"{cell['id']} 系数与独立复算不符")
