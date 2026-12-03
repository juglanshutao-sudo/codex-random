"""Scalar QR factorizations. Matrices are stored as lists of columns."""
import math
import struct
from decimal import Decimal, localcontext


def as32(x):
    return struct.unpack("!f", struct.pack("!f", x))[0]


EPS = {"binary64": 2.0**-52, "binary32": 2.0**-23}
METHODS = ("CGS", "MGS", "CGS2", "Householder")


def arithmetic(precision):
    return {"binary64": float, "binary32": as32}[precision]


def lauchli(n, mu):
    return [[1.0] + [mu if i == j else 0.0 for i in range(n)] for j in range(n)]


def dot(a, b, rnd):
    acc = 0.0
    for x, y in zip(a, b):
        acc = rnd(acc + rnd(x * y))
    return acc


class Breakdown(ArithmeticError):
    def __init__(self, column, projections):
        super().__init__(f"zero norm at column {column}")
        self.projections = projections


def gram_schmidt(columns, method, rnd):
    q, r = [], []
    count = 0
    n = len(columns)
    for j, col in enumerate(columns):
        v, coeff = col.copy(), [0.0] * n
        if method == "MGS":
            for i, old in enumerate(q):
                coeff[i] = dot(old, v, rnd)
                count += 1
                v = [rnd(x - rnd(coeff[i] * y)) for x, y in zip(v, old)]
        elif j:
            for _ in range(2 if method == "CGS2" else 1):
                h = [dot(old, v, rnd) for old in q]
                count += j
                v = [rnd(x - dot(h, coordinate, rnd)) for x, coordinate in zip(v, zip(*q))]
                for i, delta in enumerate(h):
                    coeff[i] = rnd(coeff[i] + delta)
        length = rnd(math.sqrt(dot(v, v, rnd)))
        if length == 0.0:
            raise Breakdown(j + 1, count)
        coeff[j] = length
        q.append([rnd(x / length) for x in v])
        r.append(coeff)
    return q, r, count


def reflect(col, start, v, tau, rnd):
    h = rnd(tau * dot(v, col[start:], rnd))
    col[start:] = [rnd(y - rnd(h * x)) for y, x in zip(col[start:], v)]


def householder(columns, rnd):
    n, m = len(columns), len(columns[0])
    reduced = [c.copy() for c in columns]
    reflectors = []
    for k in range(n):
        tail = reduced[k][k:]
        length = rnd(math.sqrt(dot(tail, tail, rnd)))
        if length == 0:
            continue
        sign = math.copysign(1.0, tail[0])
        v = [rnd(x / length) for x in tail]
        v[0] = rnd(v[0] + sign)
        tau = rnd(2.0 / dot(v, v, rnd))
        reflectors.append((k, v, tau))
        for j in range(k + 1, n):
            reflect(reduced[j], k, v, tau, rnd)
        reduced[k][k:] = [-sign * length] + [0.0] * (m-k-1)
    q = [[float(i == j) for i in range(m)] for j in range(n)]
    for k, v, tau in reversed(reflectors):
        for col in q:
            reflect(col, k, v, tau, rnd)
    return q, [col[:n] for col in reduced], None


def factor(columns, method, precision):
    rnd = arithmetic(precision)
    if method == "Householder":
        return householder(columns, rnd)
    if method not in METHODS:
        raise ValueError(f"unknown method {method}")
    return gram_schmidt(columns, method, rnd)


def measure(columns, q, r):
    """Independent high precision evaluation of the exact stored floats."""
    with localcontext() as ctx:
        ctx.prec = 75
        dec = Decimal.from_float
        a, q, r = ([[dec(x) for x in c] for c in mat] for mat in (columns, q, r))
        gram, errors = [], []
        for j, col in enumerate(q):
            for i in range(j+1):
                val = sum(x*y for x, y in zip(q[i], col))
                gram.append((i+1, j+1, format(val, ".64g")))
                errors.append((i, j, val - int(i == j)))
        norm_o = sum(e*e*(1 if i == j else 2) for i, j, e in errors).sqrt()
        i, j, inner = max((t for t in errors if t[0] < t[1]), key=lambda t: abs(t[2]))
        energy = sum(x*x for col in a for x in col)
        squared = Decimal(0)
        qrows = list(zip(*q))
        for col, weights in zip(a, r):
            for x, basis in zip(col, qrows):
                squared += (sum(u*w for u, w in zip(basis, weights)) - x)**2
        return dict(orth_fro=float(norm_o), orth_max=float(max(abs(e) for _, _, e in errors)),
                    rel_residual=float((squared/energy).sqrt()), worst_i=i+1, worst_j=j+1,
                    worst_dot=float(inner)), gram
