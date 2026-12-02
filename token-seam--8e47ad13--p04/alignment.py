"""Exact global, unit-edit alignment of sequences of text tokens.

Each column is (old token | None, new token | None). None denotes a gap.
"""


def full(old, new):
    """Full Needleman–Wunsch table with diagonal, delete, insert tie priority."""
    width = len(new)
    table = [list(range(width + 1))]
    for i, x in enumerate(old, 1):
        prev = table[-1]
        row = [i] + [0] * width
        for j, y in enumerate(new, 1):
            row[j] = min(prev[j - 1] + (x != y), prev[j] + 1, row[j - 1] + 1)
        table.append(row)
    i, j = len(old), width
    path = []
    while i or j:
        value = table[i][j]
        if i and j and value == table[i - 1][j - 1] + (old[i - 1] != new[j - 1]):
            i -= 1
            j -= 1
            path.append((old[i], new[j]))
        elif i and value == table[i - 1][j] + 1:
            i -= 1
            path.append((old[i], None))
        else:
            j -= 1
            path.append((None, new[j]))
    path.reverse()
    return path


def _frontier(a, b, rows, cols):
    """Return the edit distance to every prefix of the given column range."""
    costs = list(range(len(cols) + 1))
    for count, i in enumerate(rows, 1):
        diag = costs[0]
        costs[0] = count
        x = a[i]
        for k, j in enumerate(cols, 1):
            above = costs[k]
            costs[k] = min(diag + (x != b[j]), above + 1, costs[k - 1] + 1)
            diag = above
    return costs


def _split(a, b, lo, mid, hi, start, end):
    left = _frontier(a, b, range(lo, mid), range(start, end))
    right = _frontier(a, b, range(hi - 1, mid - 1, -1), range(end - 1, start - 1, -1))
    span = end - start
    return start + min(range(span + 1), key=lambda j: left[j] + right[span - j])


def seam(old, new):
    """Hirschberg reconstruction; allocate frontiers along the shorter input."""
    return _reconstruct(old, new, 0)


def hybrid(old, new, leaf_cells=256):
    """Use full traceback in subproblems whose complete table fits leaf_cells."""
    if type(leaf_cells) is not int or leaf_cells < 4:
        raise ValueError("leaf_cells must be an integer >= 4")
    return _reconstruct(old, new, leaf_cells)


def _reconstruct(old, new, leaf_cells):
    swap = len(old) < len(new)
    a, b = (new, old) if swap else (old, new)
    path = []

    def emit(x, y):
        path.append((y, x) if swap else (x, y))

    # Push the right part first to emit the alignment in forward order.
    pending = [(0, len(a), 0, len(b))]
    while pending:
        lo, hi, start, end = pending.pop()
        if start == end:
            for i in range(lo, hi):
                emit(a[i], None)
        elif lo == hi:
            for j in range(start, end):
                emit(None, b[j])
        elif leaf_cells and (hi - lo + 1) * (end - start + 1) <= leaf_cells:
            for x, y in full(a[lo:hi], b[start:end]):
                emit(x, y)
        elif hi - lo == 1:
            x = a[lo]
            matched = next((j for j in range(end - 1, start - 1, -1) if b[j] == x), end - 1)
            for j in range(start, end):
                emit(x if j == matched else None, b[j])
        else:
            mid = (hi + lo) // 2
            split = _split(a, b, lo, mid, hi, start, end)
            pending.append((mid, hi, split, end))
            pending.append((lo, mid, start, split))

    return path


def cost(path):
    return sum(x != y for x, y in path)


def replay(old, path):
    """Reject malformed columns and scripts that do not consume old exactly."""
    cursor = 0
    out = []
    for n, column in enumerate(path, 1):
        if not isinstance(column, (list, tuple)) or len(column) != 2:
            raise ValueError(f"column {n}: expected two entries")
        x, y = column
        if x is None and y is None:
            raise ValueError(f"column {n}: two gaps")
        if any(v is not None and not isinstance(v, str) for v in (x, y)):
            raise ValueError(f"column {n}: expected a text token or null")
        if x is not None:
            if cursor >= len(old) or x != old[cursor]:
                raise ValueError(f"column {n}: source mismatch at token {cursor}")
            cursor += 1
        if y is not None:
            out.append(y)
    if cursor != len(old):
        raise ValueError(f"unconsumed source at token {cursor}")
    return out
