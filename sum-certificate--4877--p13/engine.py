"""Exact discrete antidifferences over Q(n); recurrence t[n+1] = r(n)t[n]."""
import sympy as sp

n = sp.Symbol("n")


class Unsupported(ValueError):
    pass


def poly(x):
    return sp.Poly(x, n, domain=sp.QQ)


def normal_form(p, q):
    """Match monic irreducibles by translation; conjugate roots need no enumeration."""
    a, b, c = p.monic(), q.monic(), poly(1)
    shifts = set()
    a_factors = [f.monic() for f, _ in a.factor_list()[1]]
    b_factors = [f.monic() for f, _ in b.factor_list()[1]]
    for u in a_factors:
        for v in b_factors:
            degree = u.degree()
            if degree == v.degree():
                # The subleading coefficient of v(n+h) is v[d-1] + d*h.
                h = (u.nth(degree - 1) - v.nth(degree - 1)) / degree
                if h.is_Integer and h > 0 and u == v.shift(h):
                    shifts.add(int(h))
    for h in sorted(shifts):
        common = a.gcd(b.shift(h))
        if common.degree() == 0:
            continue
        if c.degree() + h * common.degree() > 64:
            raise Unsupported("正规形 C 的次数超过 64")
        a = a.exquo(common)
        b = b.exquo(common.shift(-h))
        for j in range(1, h + 1):
            c *= common.shift(-j)
    return a.mul_ground(p.LC()/q.LC()), b, c


def candidate_degrees(a, back, c):
    k = max(a.degree(), back.degree())
    if a.degree() != back.degree() or a.LC() != back.LC():
        candidates = [c.degree() - k]
    else:
        sub = (back.nth(k-1) - a.nth(k-1))/a.LC() if k else 0
        candidates = [c.degree() - k + 1, sub]
    return sorted({int(d) for d in candidates if sp.sympify(d).is_Integer and d >= 0})


def coeffs(p):
    return [str(x) for x in reversed(p.all_coeffs())]


def encode(expr):
    p, q = sp.cancel(expr).as_numer_denom()
    return {"num": coeffs(poly(p)), "den": coeffs(poly(q))}


def solve(r):
    if r == 0:
        raise Unsupported("相邻项比必须是非零有理函数")
    p, q = map(poly, sp.cancel(r).as_numer_denom())
    a, b, c = normal_form(p, q)
    back = b.shift(-1)
    degrees = candidate_degrees(a, back, c)
    out = dict(ratio=str(r), A=str(a.as_expr()), B=str(b.as_expr()), C=str(c.as_expr()),
               candidate_degrees=degrees)
    obstruction = dict(schema="gosper-obstruction/1", ratio=encode(r), A=coeffs(a),
                       B=coeffs(b), C=coeffs(c), candidate_degrees=degrees)
    if not degrees:
        return dict(out, status="no_solution", obstruction=obstruction, reason="没有非负整数候选次数")
    affordable = [d for d in degrees if d <= 64]
    if not affordable:
        raise Unsupported("多项式未知量次数超过 64")
    degree = max(affordable)
    out["searched_degree"] = degree
    # Column j records the image of n**j under the linear difference operator.
    columns = [a * poly(n+1)**j - back * poly(n)**j for j in range(degree+1)]
    height = int(max(c.degree(), *(col.degree() for col in columns))) + 1
    matrix = sp.Matrix(height, degree+1, lambda i, j: columns[j].nth(i))
    rhs = sp.Matrix([c.nth(i) for i in range(height)])
    reduced, pivots = matrix.row_join(rhs).rref()
    if degree+1 in pivots:
        if degree < max(degrees):
            raise Unsupported(f"次数 {degree} 的方程不相容，剩余候选次数超过 64")
        # The left null vector is an exact contradiction after multiplying both sides.
        witness = next(v for v in matrix.T.nullspace() if v.dot(rhs) != 0)
        obstruction["left_null_witness"] = [str(y/witness.dot(rhs)) for y in witness]
        return dict(out, status="no_solution", obstruction=obstruction,
                    rank=len(pivots)-1, augmented_rank=len(pivots),
                    reason="系数矩阵与增广矩阵的秩不同")
    x = sum(reduced[i, -1]*n**j for i, j in enumerate(pivots))
    multiplier = sp.cancel(back.as_expr()*x/c.as_expr())
    residual = sp.cancel(r*multiplier.subs(n, n+1) - multiplier - 1)
    if residual != 0:
        raise ArithmeticError("证书复核失败")
    proof = dict(schema="forward-gosper/1", ratio=encode(r), multiplier=encode(multiplier))
    return dict(out, status="certified", X=str(x), R=str(multiplier), residual="0", proof=proof)
