"""Exact small integer presentation reduction. Operations use zero-based indices."""

from math import gcd, lcm

MAX_BITS = 768
MAX_OPS = 8192


class LimitError(ValueError):
    pass


def bounded(values):
    if any(x.bit_length() > MAX_BITS for x in values):
        raise LimitError(f"intermediate integer exceeds {MAX_BITS} bits")


def move(v, op, inverse=False):
    """Apply one elementary row operation to a column vector in place."""
    kind, i, *args = op
    if kind.endswith("swap"):
        j, = args
        v[i], v[j] = v[j], v[i]
    elif kind.endswith("neg"):
        v[i] = -v[i]
    else:
        j, q = args
        v[i] += (-q if inverse else q) * v[j]
        bounded([v[i]])


def smith(rows, n):
    a = [row[:] for row in rows]
    m = len(a)
    ops = []

    def record(op):
        if len(ops) >= MAX_OPS:
            raise LimitError(f"reduction exceeds {MAX_OPS} operations")
        ops.append(op)
        if op[0].startswith("col"):
            for row in a:
                move(row, op)
        else:
            kind, i, *args = op
            if kind == "row_swap":
                j, = args
                a[i], a[j] = a[j], a[i]
            elif kind == "row_neg":
                a[i] = [-x for x in a[i]]
            else:
                j, q = args
                a[i] = [x + q*y for x, y in zip(a[i], a[j])]
                bounded(a[i])

    diag = []
    for k in range(min(m, n)):
        candidates = [(abs(a[i][j]), i, j) for i in range(k, m)
                      for j in range(k, n) if a[i][j]]
        if not candidates:
            break
        _, i, j = min(candidates)
        if i != k:
            record(["row_swap", k, i])
        if j != k:
            record(["col_swap", k, j])
        while True:
            if a[k][k] < 0:
                record(["row_neg", k])
            # Euclid on the pivot column and row: every nonzero remainder
            # can replace the pivot by a strictly smaller positive integer.
            for i in range(k+1, m):
                if a[i][k]:
                    q, r = divmod(a[i][k], a[k][k])
                    if q:
                        record(["row_add", i, k, -q])
                    if r:
                        record(["row_swap", k, i])
                    break
            else:
                for j in range(k+1, n):
                    if a[k][j]:
                        q, r = divmod(a[k][j], a[k][k])
                        if q:
                            record(["col_add", j, k, -q])
                        if r:
                            record(["col_swap", k, j])
                        break
                else:
                    offender = next((i for i in range(k+1, m)
                                     if any(x % a[k][k] for x in a[i][k+1:])), None)
                    if offender is None:
                        break
                    # Introduce the offending entry in the pivot row.
                    record(["row_add", k, offender, 1])
        diag.append(a[k][k])
    return diag, ops


def push_query(q, ops):
    out = q[:]
    for op in ops:
        if op[0].startswith("row"):
            move(out, op)
    return out


def lift_generator(i, rank, ops):
    v = [int(i == j) for j in range(rank)]
    for op in reversed(ops):
        if op[0].startswith("row"):
            move(v, op, inverse=True)
    return v


def element_order(diag, q):
    if any(q[len(diag):]):
        return None
    return lcm(*(d // gcd(d, x) for d, x in zip(diag, q)))


def lift_filling(diag, q, order, n, ops):
    v = [order*x//d for d, x in zip(diag, q)] + [0]*(n-len(diag))
    # A column addition C_i += t C_j multiplies on the right by I+tE_ji.
    for op in reversed(ops):
        if op[0].startswith("col"):
            if op[0] == "col_add":
                _, i, j, t = op
                move(v, ["row_add", j, i, t])
            else:
                move(v, op)
    return v
