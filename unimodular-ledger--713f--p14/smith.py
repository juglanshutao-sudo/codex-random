"""Exact Smith decomposition with a tape of elementary basis changes."""


def eye(n):
    return [[int(i == j) for j in range(n)] for i in range(n)]


def matvec(a, x):
    return [sum(v * t for v, t in zip(row, x)) for row in a]


def check_problem(a, b, columns=None):
    if not isinstance(a, list) or any(not isinstance(row, list) for row in a):
        raise ValueError("A 应为按行写入的二维数组")
    if columns is None:
        columns = len(a[0]) if a else 0
    if type(columns) is not int or columns < 0:
        raise ValueError("columns 应为非负整数")
    if any(len(row) != columns for row in a):
        raise ValueError("A 各行应等长，且与 columns 相符")
    if not isinstance(b, list) or len(b) != len(a):
        raise ValueError("b 的长度应等于方程数")
    if any(type(v) is not int for row in [*a, b] for v in row):
        raise ValueError("A、b 只接受整数")
    return len(a), columns


def rowop(matrix, kind, i, j=None, factor=None):
    if kind == "swap":
        matrix[i], matrix[j] = matrix[j], matrix[i]
    elif kind == "neg":
        matrix[i] = [-v for v in matrix[i]]
    else:
        matrix[i] = [x + factor*y for x, y in zip(matrix[i], matrix[j])]


def colop(matrix, kind, i, j=None, factor=None):
    for row in matrix:
        if kind == "swap":
            row[i], row[j] = row[j], row[i]
        elif kind == "neg":
            row[i] = -row[i]
        else:
            row[i] += factor*row[j]


def solve(a, b, columns=None):
    m, n = check_problem(a, b, columns)
    d, u, v = [row[:] for row in a], eye(m), eye(n)
    steps = []

    def move(axis, kind, *args):
        steps.append([axis, kind, *args])
        transform, basis = (rowop, u) if axis == "R" else (colop, v)
        transform(d, kind, *args)
        transform(basis, kind, *args)

    rank = 0
    for k in range(min(m, n)):
        nonzero = ((abs(d[i][j]), i, j) for i in range(k, m)
                   for j in range(k, n) if d[i][j])
        pivot = min(nonzero, default=None)
        if pivot is None:
            break
        _, i, j = pivot
        if i != k:
            move("R", "swap", k, i)
        if j != k:
            move("C", "swap", k, j)
        while True:
            # Row/column Euclidean divisions reduce |pivot| whenever a
            # remainder survives. Exact division simply clears that entry.
            below = next((i for i in range(k+1, m) if d[i][k]), None)
            if below is not None:
                q = d[below][k] // d[k][k]
                if q:
                    move("R", "add", below, k, -q)
                if d[below][k]:
                    move("R", "swap", below, k)
                continue
            right = next((j for j in range(k+1, n) if d[k][j]), None)
            if right is not None:
                q = d[k][right] // d[k][k]
                if q:
                    move("C", "add", right, k, -q)
                if d[k][right]:
                    move("C", "swap", right, k)
                continue
            # If the corner fails to divide the trailing block, expose that
            # entry in its row. The next column division strictly shrinks it.
            offender = next((i for i in range(k+1, m)
                             if any(d[i][j] % d[k][k] for j in range(k+1, n))), None)
            if offender is None:
                break
            move("R", "add", k, offender, 1)
        if d[k][k] < 0:
            move("R", "neg", k)
        rank += 1

    c = matvec(u, b)
    cert = {"format": "integer-ledger/1", "shape": [m,n], "D": d, "U": u,
            "V": v, "rank": rank, "Ub": c, "steps": steps}
    for i, t in enumerate(c):
        modulus = d[i][i] if i < rank else 0
        residue = t % modulus if modulus else t
        if residue:
            cert["result"] = {"kind": "obstruction", "row": i, "w": u[i][:],
                              "modulus": modulus, "value": t, "remainder": residue}
            return cert
    z = [c[i] // d[i][i] if i < rank else 0 for i in range(n)]
    cert["result"] = {"kind": "affine", "particular": matvec(v, z),
                      "basis": [[row[j] for row in v] for j in range(rank, n)]}
    return cert
