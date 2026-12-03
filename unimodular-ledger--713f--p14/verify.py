"""Independent certificate verifier. No import from the solver.

Usage: python3 verify.py problem.json certificate.json
"""
import argparse
import json
import sys


def require(test, message):
    if not test:
        raise ValueError(message)


def vector(x, size):
    return isinstance(x, list) and len(x) == size and all(type(i) is int for i in x)


def matrix(x, rows, cols):
    return isinstance(x, list) and len(x) == rows and all(vector(r, cols) for r in x)


def identity(n):
    return [[int(r == c) for c in range(n)] for r in range(n)]


def product(a, b, cols):
    # An elementary matrix has only n+1 nonzero entries at most. Work
    # from the ordinary product definition and skip provably zero terms.
    nonzero = [[(j, value) for j, value in enumerate(row) if value] for row in b]
    out = []
    for row in a:
        result = [0] * cols
        for k, x in enumerate(row):
            if x:
                for j, y in nonzero[k]:
                    result[j] += x * y
        out.append(result)
    return out


def dot(x, y):
    return sum(a*b for a,b in zip(x,y))


def determinant(a):
    # Fraction-free Bareiss elimination (empty determinant = 1).
    if not a:
        return 1
    rows = [r[:] for r in a]
    scale, sign = 1, 1
    for k in range(len(rows)-1):
        i = next((i for i in range(k, len(rows)) if rows[i][k]), None)
        if i is None:
            return 0
        if i != k:
            rows[i], rows[k] = rows[k], rows[i]
            sign *= -1
        current = rows[k][k]
        for i in range(k+1, len(rows)):
            for j in range(k+1, len(rows)):
                rows[i][j] = (rows[i][j]*current - rows[i][k]*rows[k][j]) // scale
        scale = current
    return sign*rows[-1][-1]


def elementary(step, size):
    require(isinstance(step, list) and len(step) >= 3, "操作记录结构错误")
    axis, kind, i, *tail = step
    require(axis in ("R", "C") and kind in ("swap", "neg", "add"), "未知操作")
    require(type(i) is int and 0 <= i < size, "操作目标索引越界")
    e = identity(size)
    if kind == "neg":
        require(not tail, "取负操作参数错误")
        e[i][i] = -1
    else:
        require(len(tail) == (1 if kind == "swap" else 2), "交换或倍加参数错误")
        j = tail[0]
        require(type(j) is int and 0 <= j < size and i != j, "操作源索引错误")
        if kind == "swap":
            e[i], e[j] = e[j], e[i]
        else:
            require(type(tail[1]) is int, "倍数应为整数")
            r, c = (i,j) if axis == "R" else (j,i)
            e[r][c] = tail[1]
    return e


def replay(a, b, n, steps):
    left, right = identity(len(a)), identity(n)
    current = [row[:] for row in a]
    rhs = list(b)
    for step in steps:
        require(isinstance(step, list) and len(step) >= 3, "操作记录结构错误")
        row = step[0] == "R"
        e = elementary(step, len(a) if row else n)
        if row:
            left = product(e, left, len(a))
            current = product(e, current, n)
            rhs = [dot(r, rhs) for r in e]
        else:
            right = product(right, e, n)
            current = product(current, e, n)
        yield current, rhs, left, right


def verify(problem, cert):
    require(isinstance(problem, dict) and isinstance(cert, dict), "题目与证书应为对象")
    require(cert.get("format") == "integer-ledger/1", "未知证书版本")
    a, b = problem.get("A"), problem.get("b")
    require(isinstance(a, list) and (not a or isinstance(a[0], list)), "A 需为矩阵")
    m = len(a)
    n = problem.get("columns", len(a[0]) if a else 0)
    require(type(n) is int and n >= 0 and matrix(a,m,n) and vector(b,m), "输入形状或整数类型错误")
    require(vector(cert.get("shape"),2) and cert["shape"] == [m,n], "形状不匹配")
    u,v,d,c = (cert.get(k) for k in ("U","V","D","Ub"))
    require(matrix(u,m,m) and matrix(v,n,n) and matrix(d,m,n) and vector(c,m), "证书矩阵或右端项形状错误")
    require(abs(determinant(u)) == abs(determinant(v)) == 1, "换基矩阵非幺模")
    require(product(product(u,a,n),v,n) == d, "U A V 与 D 不一致")
    require([dot(row,b) for row in u] == c, "变换右端项与 U b 不符")
    require(all(x == 0 for i,r in enumerate(d) for j,x in enumerate(r) if i != j), "D 有非对角项")
    diag = [d[i][i] for i in range(min(m,n))]
    rank = sum(x != 0 for x in diag)
    require(all(x > 0 for x in diag[:rank]) and all(x == 0 for x in diag[rank:]), "主元符号或零尾错误")
    require(all(y % x == 0 for x,y in zip(diag[:rank],diag[1:rank])), "不变因子整除链错误")
    require(type(cert.get("rank")) is int and cert["rank"] == rank, "秩错误")
    steps = cert.get("steps")
    require(isinstance(steps, list), "操作账本应为数组")
    last = (a,b,identity(m),identity(n))
    for last in replay(a,b,n,steps):
        pass
    require(last == (d,c,u,v), "账本回放终点与证书不符")

    result = cert.get("result")
    require(isinstance(result,dict), "缺少求解证书")
    if result.get("kind") == "affine":
        x, basis = result.get("particular"), result.get("basis")
        require(vector(x,n) and [dot(row,x) for row in a] == b, "特解不满足原方程")
        require(matrix(basis,n-rank,n), "解格基的形状错误")
        # Enforce the format's V-column convention: merely checking A*K=0
        # would also accept an index-two sublattice, e.g. 2*K.
        require(basis == [[r[j] for r in v] for j in range(rank,n)], "解格基与 V 的自由列不符")
    else:
        require(result.get("kind") == "obstruction", "未知求解结论")
        i,w = result.get("row"),result.get("w")
        require(type(i) is int and 0 <= i < m and vector(w,m) and w == u[i], "障碍见证行错误")
        s = diag[i] if i < rank else 0
        t = dot(w,b)
        wa = [sum(w[k]*a[k][j] for k in range(m)) for j in range(n)]
        rem = t % s if s else t
        require(all((v % s if s else v) == 0 for v in wa) and rem != 0, "原坐标下的障碍不成立")
        require(all(type(result.get(k)) is int and result[k] == expected for k,expected in
                    (("modulus",s),("value",t),("remainder",rem))), "障碍数值错误")
    return True


def read_json(path):
    if path == "-":
        return json.load(sys.stdin)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    p = argparse.ArgumentParser(description="独立核验换基和解格证书")
    p.add_argument("problem")
    p.add_argument("certificate")
    args = p.parse_args()
    try:
        verify(read_json(args.problem),read_json(args.certificate))
    except (ValueError,OSError) as exc:
        print(f"证书未通过：{exc}", file=sys.stderr)
        return 1
    print("通过：U A V = D、幺模性、整除链、逐步回放与原方程结论已核验。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
