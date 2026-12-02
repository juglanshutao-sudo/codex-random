"""Exact rank and independently checkable witnesses for matrices over prime fields."""
from collections import deque
from math import isqrt


def validate_matrix(rows, ncols, prime):
    if type(prime) is not int or not 2 <= prime <= 2**31 - 1:
        raise ValueError("p must be a prime between 2 and 2147483647")
    if any(prime % d == 0 for d in range(2, isqrt(prime) + 1)):
        raise ValueError("the modulus must be prime")
    if type(ncols) is not int or ncols < 0 or not isinstance(rows, list):
        raise ValueError("expected nonnegative ncols and an array of rows")
    if any(not isinstance(row, list) or len(row) != ncols for row in rows):
        raise ValueError("every row must contain ncols entries")
    if any(type(value) is not int for row in rows for value in row):
        raise ValueError("matrix entries must be integers")
    return [[value % prime for value in row] for row in rows]


def structure(rows, ncols):
    edges = [[c for c, value in enumerate(row) if value] for row in rows]
    left = [-1] * len(rows)
    right = [-1] * ncols

    def walk(starts):
        queue = deque(starts)
        seen_rows = set(queue)
        parent_column = {}
        while queue:
            row = queue.popleft()
            for col in edges[row]:
                if left[row] == col or col in parent_column:
                    continue
                parent_column[col] = row
                partner = right[col]
                if partner == -1:
                    return col, seen_rows, parent_column
                if partner not in seen_rows:
                    seen_rows.add(partner)
                    queue.append(partner)
        return -1, seen_rows, parent_column

    for start in range(len(rows)):
        end, _, parents = walk([start])
        while end != -1:
            row = parents[end]
            previous = left[row]
            left[row], right[end] = end, row
            end = previous
    _, reachable_rows, reachable_cols = walk(i for i, col in enumerate(left) if col == -1)
    matching = [[row, col] for row, col in enumerate(left) if col != -1]
    return matching, {
        "rows": sorted(set(range(len(rows))) - reachable_rows),
        "cols": sorted(reachable_cols),
    }


def reduce_rows(rows, ncols, prime):
    work = [row[:] for row in rows]
    labels = list(range(len(rows)))
    pivot_rows, pivot_cols = [], []
    for col in range(ncols):
        k = len(pivot_cols)
        candidate = next((r for r in range(k, len(rows)) if work[r][col]), None)
        if candidate is None:
            continue
        work[k], work[candidate] = work[candidate], work[k]
        labels[k], labels[candidate] = labels[candidate], labels[k]
        inverse = pow(work[k][col], -1, prime)
        work[k] = [value * inverse % prime for value in work[k]]
        for r, row in enumerate(work):
            factor = row[col]
            if r != k and factor:
                work[r] = [(a - factor * b) % prime for a, b in zip(row, work[k])]
        pivot_cols.append(col)
        pivot_rows.append(labels[k])
    return work, pivot_rows, pivot_cols


def analyze(rows, ncols, prime):
    rows = validate_matrix(rows, ncols, prime)
    matching, cover = structure(rows, ncols)
    rref, pivot_rows, pivot_cols = reduce_rows(rows, ncols, prime)
    pivots = set(pivot_cols)
    kernel = []
    for col in range(ncols):
        if col not in pivots:
            vector = [0] * ncols
            vector[col] = 1
            for r, pivot in enumerate(pivot_cols):
                vector[pivot] = -rref[r][col] % prime
            kernel.append(vector)
    return dict(rows=rows, ncols=ncols, prime=prime, structural_rank=len(matching),
                matching=matching, cover=cover, field_rank=len(pivots),
                minor_rows=pivot_rows, minor_cols=pivot_cols, right_kernel=kernel)


def indices(values, limit, label):
    if not isinstance(values, list) or any(type(v) is not int or not 0 <= v < limit for v in values):
        raise ValueError("invalid indices in " + label)
    if len(set(values)) != len(values):
        raise ValueError("duplicate indices in " + label)
    return set(values)


def verify(result):
    """Check structural bounds, a nonsingular minor and a free-coordinate kernel basis."""
    if not isinstance(result, dict):
        raise ValueError("expected certificate object")
    prime, ncols = result["prime"], result["ncols"]
    rows = validate_matrix(result["rows"], ncols, prime)
    nrows = len(rows)
    matching, cover = result["matching"], result["cover"]
    if not isinstance(matching, list) or any(not isinstance(edge, list) or len(edge) != 2 for edge in matching):
        raise ValueError("invalid matching")
    indices([edge[0] for edge in matching], nrows, "matching rows")
    indices([edge[1] for edge in matching], ncols, "matching columns")
    if any(not rows[r][c] for r, c in matching):
        raise ValueError("matching uses absent edge")
    left = indices(cover["rows"], nrows, "cover rows")
    right = indices(cover["cols"], ncols, "cover columns")
    s = result["structural_rank"]
    if type(s) is not int or len(left) + len(right) != s or len(matching) != s:
        raise ValueError("unequal structural bounds")
    if any(v and r not in left and c not in right for r, row in enumerate(rows) for c, v in enumerate(row)):
        raise ValueError("uncovered edge")
    mr, mc = result["minor_rows"], result["minor_cols"]
    indices(mr, nrows, "minor rows")
    pivots = indices(mc, ncols, "minor columns")
    rank = result["field_rank"]
    if type(rank) is not int or rank != len(mr) or rank != len(mc) or rank > s:
        raise ValueError("rank and minor sizes disagree")
    minor = [[rows[r][c] for c in mc] for r in mr]
    if len(reduce_rows(minor, rank, prime)[2]) != rank:
        raise ValueError("singular minor")
    free = [c for c in range(ncols) if c not in pivots]
    basis = result["right_kernel"]
    if not isinstance(basis, list) or len(basis) != len(free):
        raise ValueError("kernel dimension mismatch")
    for i, vector in enumerate(basis):
        if not isinstance(vector, list) or len(vector) != ncols or any(type(v) is not int for v in vector):
            raise ValueError("invalid kernel vector")
        if any(vector[col] % prime != (j == i) for j, col in enumerate(free)):
            raise ValueError("kernel free block is not identity")
        if any(sum(a * b for a, b in zip(row, vector)) % prime for row in rows):
            raise ValueError("vector not in kernel")
