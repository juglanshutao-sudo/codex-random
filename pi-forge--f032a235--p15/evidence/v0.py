"""Stage zero. Run from the project directory with python -B -m evidence.v0."""
from fractions import Fraction as Q
from piforge.algebra import kernel


def check(matrix, order, wanted_pivots, wanted_basis):
    pivots, basis = kernel(matrix, order)
    assert pivots == wanted_pivots and basis == wanted_basis
    residuals = [[sum(a*b for a, b in zip(row, vector)) for row in matrix] for vector in basis]
    assert all(all(y == 0 for y in col) for col in residuals)
    print(f"pivots={pivots} basis={basis} all_residuals_zero=True")


if __name__ == "__main__":
    check([[1, 1, 0, 0, 1], [1, -3, 1, 1, -1], [-2, 0, -1, 0, -1]],
          [1, 2, 3, 0, 4], [1, 2, 3], [[1, -1, -2, -2, 0], [0, -1, -1, -1, 1]])
    check([[Q(1, 3), Q(1, 2)]], [0, 1], [0], [[-3, 2]])
    check([[1, 1], [1, 1 + Q(1, 10**30)]], [0, 1], [0, 1], [])
