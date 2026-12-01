"""Small exact rectangular matrices. Width is explicit for zero-row matrices."""
from fractions import Fraction
from math import gcd, lcm


def reduce_rows(matrix, width):
    rows = [[Fraction(x) for x in row] for row in matrix]
    pivots = []
    for col in range(width):
        target = len(pivots)
        source = next((i for i in range(target, len(rows)) if rows[i][col]), None)
        if source is None:
            continue
        rows[target], rows[source] = rows[source], rows[target]
        divisor = rows[target][col]
        rows[target] = [value / divisor for value in rows[target]]
        for i, row in enumerate(rows):
            if i != target and row[col]:
                factor = row[col]
                rows[i] = [a - factor * b for a, b in zip(row, rows[target])]
        pivots.append(col)
    return rows, pivots


def columns(matrix, indices):
    return [[row[j] for j in indices] for row in matrix]


def primitive(vector):
    """Clear denominators and divide out content, keeping the free exponent positive."""
    multiple = lcm(*(value.denominator for value in vector))
    integral = [int(multiple * value) for value in vector]
    content = gcd(*integral)
    return [x // content for x in integral]


def kernel(matrix, order):
    """Return independent column indices and primitive kernel vectors in original order."""
    width = len(order)
    reduced, pivots = reduce_rows(columns(matrix, order), width)
    basis = []
    for free in range(width):
        if free in pivots:
            continue
        vector = [Fraction(0)] * width
        vector[order[free]] = Fraction(1)
        for row, pivot in enumerate(pivots):
            vector[order[pivot]] = -reduced[row][free]
        basis.append(primitive(vector))
    return [order[i] for i in pivots], basis
