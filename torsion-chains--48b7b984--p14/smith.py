"""Exact small integer presentation reduction. Operations use zero-based indices."""

from math import gcd, lcm

MAX_BITS = 768
MAX_OPS = 8192


class LimitError(ValueError):
    pass


def bounded(values, stats=None):
    bits = max((x.bit_length() for x in values), default=0)
    if stats is not None:
        stats["peak_bits"] = max(stats["peak_bits"], bits)
    if bits > MAX_BITS:
        raise LimitError(f"intermediate integer exceeds {MAX_BITS} bits ({bits} observed)")


def move(v, op, inverse=False, stats=None):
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
        bounded([v[i]], stats)


def smith(rows, n, limit=MAX_OPS, stats=None, light_pivot=False):
    a = [row[:] for row in rows]
    m = len(a)
    ops = []

    def record(op):
        if len(ops) >= limit:
            raise LimitError(f"exhausted remaining operation budget ({limit})")
        ops.append(op)
        if stats is not None:
            stats["reduction_operations"] = len(ops)
        if op[0].startswith("col"):
            for row in a:
                move(row, op, stats=stats)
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
                bounded(a[i], stats)

    diag = []
    for k in range(min(m, n)):
        # A small absolute pivot limits Euclidean remainder size. The third
        # attempt breaks ties by the product of active row/column L1 norms.
        # Favoring lighter rows/columns changes the associated basis vectors.
        row_weight = [1]*m
        col_weight = [1]*n
        if light_pivot:
            row_weight = [sum(abs(x) for x in row[k:]) for row in a]
            col_weight = [sum(abs(row[j]) for row in a[k:]) for j in range(n)]
        candidates = [(abs(a[i][j]), row_weight[i]*col_weight[j], i, j)
                      for i in range(k, m) for j in range(k, n) if a[i][j]]
        if not candidates:
            break
        _, _, i, j = min(candidates)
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


def push_query(q, ops, stats=None):
    out = q[:]
    for op in ops:
        if op[0].startswith("row"):
            move(out, op, stats=stats)
    return out


def lift_generator(i, rank, ops, stats=None):
    v = [int(i == j) for j in range(rank)]
    for op in reversed(ops):
        if op[0].startswith("row"):
            move(v, op, inverse=True, stats=stats)
    return v


def element_order(diag, q):
    if any(q[len(diag):]):
        return None
    return lcm(*(d // gcd(d, x) for d, x in zip(diag, q)))


def lift_filling(diag, q, order, n, ops, stats=None):
    v = [order*x//d for d, x in zip(diag, q)] + [0]*(n-len(diag))
    bounded(v, stats)
    # A column addition C_i += t C_j multiplies on the right by I+tE_ji.
    for op in reversed(ops):
        if op[0].startswith("col"):
            if op[0] == "col_add":
                _, i, j, t = op
                move(v, ["row_add", j, i, t], stats=stats)
            else:
                move(v, op, stats=stats)
    return v
