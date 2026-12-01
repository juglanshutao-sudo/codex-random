"""Rank witnesses: a nonzero square minor proves a rank lower bound."""
from fractions import Fraction


def determinant(matrix):
    """Bareiss elimination with row swaps, valid over Q; det(empty) = 1."""
    rows = [list(map(Fraction, row)) for row in matrix]
    if not rows:
        return Fraction(1)
    sign, previous = 1, Fraction(1)
    for k in range(len(rows) - 1):
        pivot = next((i for i in range(k, len(rows)) if rows[i][k]), None)
        if pivot is None:
            return Fraction(0)
        if pivot != k:
            rows[k], rows[pivot] = rows[pivot], rows[k]
            sign = -sign
        for i in range(k + 1, len(rows)):
            for j in range(k + 1, len(rows)):
                rows[i][j] = (rows[k][k] * rows[i][j] - rows[i][k] * rows[k][j]) / previous
        previous = rows[k][k]
    return sign * rows[-1][-1]


def minor(matrix, rows, cols):
    return determinant([[matrix[i][j] for j in cols] for i in rows])
