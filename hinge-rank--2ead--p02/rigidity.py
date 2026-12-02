"""Exact 2-D rigidity for small simple graphs. Edges use vertex indices."""
from fractions import Fraction
from itertools import combinations


def generic_basis(n, edges):
    """Greedy independent basis in the planar rigidity matroid (Laman)."""
    subsets = [sum(1 << v for v in subset) for k in range(2, n + 1)
               for subset in combinations(range(n), k)]
    capacity = {s: 2 * s.bit_count() - 3 for s in subsets}
    counts = dict.fromkeys(subsets, 0)
    basis, rejected = [], []
    for a, b in edges:
        pair = (1 << a) | (1 << b)
        containers = [s for s in subsets if s & pair == pair]
        tight = next((s for s in containers if counts[s] == capacity[s]), None)
        if tight is None:
            basis.append((a, b))
            for s in containers:
                counts[s] += 1
        else:
            # The tight basis edges on S, plus this edge, violate sparsity.
            vertices = [v for v in range(n) if tight & (1 << v)]
            bars = [edge for edge in basis if all(v in vertices for v in edge)]
            rejected.append(((a, b), vertices, [*bars, (a, b)]))
    return basis, rejected


def rigidity_matrix(points, edges):
    """Jacobian of one half of the squared bar lengths."""
    matrix = []
    for a, b in edges:
        row = [0] * (2 * len(points))
        for axis in range(2):
            delta = points[a][axis] - points[b][axis]
            row[2 * a + axis] = delta
            row[2 * b + axis] = -delta
        matrix.append(row)
    return matrix


def rref(rows, width):
    matrix = [list(map(Fraction, row)) for row in rows]
    pivots = []
    for column in range(width):
        lead = len(pivots)
        pivot = next((i for i in range(lead, len(matrix)) if matrix[i][column]), None)
        if pivot is None:
            continue
        matrix[lead], matrix[pivot] = matrix[pivot], matrix[lead]
        divisor = matrix[lead][column]
        matrix[lead] = [v / divisor for v in matrix[lead]]
        for i, row in enumerate(matrix):
            if i != lead and row[column]:
                multiple = row[column]
                matrix[i] = [a - multiple * b for a, b in zip(row, matrix[lead])]
        pivots.append(column)
    return matrix, pivots


def rank(rows, width):
    return len(rref(rows, width)[1])


def motion_certificate(points, bars):
    """Extract one vector independent of all restricted Euclidean motions."""
    width = 2 * len(points)
    matrix = rigidity_matrix(points, bars)
    reduced, pivots = rref(matrix, width)
    trivial = [
        [1, 0] * len(points), [0, 1] * len(points),
        [v for x, y in points for v in (-y, x)],
    ]
    trivial_dimension = rank(trivial, width)
    dimension = width - len(pivots) - trivial_dimension
    witness = None
    if dimension:
        for free in range(width):
            if free in pivots:
                continue
            vector = [Fraction(0)] * width
            vector[free] = Fraction(1)
            for i, pivot in enumerate(pivots):
                vector[pivot] = -reduced[i][free]
            if rank(trivial + [vector], width) > trivial_dimension:
                witness = vector
                break
        if witness is None:
            raise ArithmeticError("Failed to extract the nontrivial motion")
    return len(pivots), trivial_dimension, dimension, witness


def brace_proof(rows, candidate):
    """Return a unit-rate flex, or weights expressing the candidate in the rows.

    Solve R^T w = b^T, tracking each equation's original linear combination.
    An inconsistent equation reads 0 = y.b, where Ry = 0. Normalizing y
    gives directly checkable evidence that adding the brace removes a motion.
    """
    width = len(candidate)
    count = len(rows)
    equations = []
    for axis in range(width):
        column = [row[axis] for row in rows]
        identity_row = [int(i == axis) for i in range(width)]
        equations.append(column + [candidate[axis]] + identity_row)
    reduced, pivots = rref(equations, count)
    for equation in reduced[len(pivots):]:
        rate = equation[count]
        if rate:
            return "unit_rate_motion", [v / rate for v in equation[count + 1:]]
    weights = [Fraction(0)] * count
    for index, pivot in enumerate(pivots):
        weights[pivot] = reduced[index][count]
    return "row_combination", weights
