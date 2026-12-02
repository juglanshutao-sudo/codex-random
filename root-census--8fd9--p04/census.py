"""Closed-interval real-root census with independently comparable grid scan."""
import argparse
import json
from dataclasses import asdict
from fractions import Fraction as F
from polynomial import Work, poly, square_free, sturm, value


def scan(p, a, b, cells):
    if not p or a > b or cells < 1:
        raise ValueError("需要非零多项式、递增或相等端点、正格数")
    work = Work()
    nodes = [a] if a == b else [a + (b - a) * F(i, cells) for i in range(cells + 1)]
    hits = []
    previous = None
    for i, x in enumerate(nodes):
        y = value(p, x, work)
        if not y:
            hits.append({"left": str(x), "right": str(x), "kind": "point"})
        elif i and previous * y < 0:
            hits.append({"left": str(nodes[i - 1]), "right": str(x), "kind": "sign_change"})
        previous = y
    return {"detected": len(hits), "hits": hits, "work": asdict(work)}


class Variations:
    def __init__(self, p, work):
        self.chain = sturm(p, work)
        self.work = work
        self.cache = {}

    def at(self, x):
        if x not in self.cache:
            values = [value(p, x, self.work) for p in self.chain]
            signs = [v > 0 for v in values if v]
            changes = sum(l != r for l, r in zip(signs, signs[1:]))
            self.cache[x] = changes, values[0] == 0
        return self.cache[x]


def isolate(p, a, b, width):
    if not p or a > b or width <= 0:
        raise ValueError("需要非零多项式、递增或相等端点、正区间宽度")
    work = Work()
    radical, factors = square_free(p, work)
    all_roots = Variations(radical, work)
    groups = [(factor, m, all_roots if factor == radical else Variations(factor, work))
              for factor, m in factors]

    def certificate(left, right):
        vl, zl = all_roots.at(left)
        vr, zr = all_roots.at(right)
        if left == right:
            assert zl
        else:
            assert vl - vr == 1
        for factor, m, group in groups:
            gl, _ = group.at(left)
            gr, zero = group.at(right)
            if (zero if left == right else gl - gr == 1):
                return {"left": str(left), "right": str(right),
                        "kind": "point" if left == right else "(left,right]",
                        "multiplicity": m, "vl": vl, "vr": vr,
                        "factor_desc": [str(c) for c in reversed(factor)]}
        raise ArithmeticError("missing square-free factor")

    roots = []
    if all_roots.at(a)[1]:
        roots.append(certificate(a, a))
    pending = [(a, b)]
    while pending:
        left, right = pending.pop()
        vl, _ = all_roots.at(left)
        vr, right_zero = all_roots.at(right)
        count = vl - vr  # The left endpoint is excluded.
        if not count:
            continue
        if count == 1 and right_zero:
            roots.append(certificate(right, right))
        elif count == 1 and right - left <= width:
            roots.append(certificate(left, right))
        else:
            mid = (left + right) / 2
            pending.extend([(mid, right), (left, mid)])
    return {"distinct": len(roots), "with_multiplicity": sum(r["multiplicity"] for r in roots),
            "radical_desc": [str(c) for c in reversed(radical)], "roots": roots,
            "work": asdict(work)}


def main():
    parser = argparse.ArgumentParser(description="变号扫描与精确实根隔离。系数按降幂，以逗号分开。")
    parser.add_argument("--coeffs", required=True, help="例如 --coeffs=9,-6,1")
    parser.add_argument("--left", default="0")
    parser.add_argument("--right", default="1")
    parser.add_argument("--width", default="1/1024")
    parser.add_argument("--cells", type=int, default=32)
    args = parser.parse_args()
    try:
        p = poly(reversed([int(c) for c in args.coeffs.split(",")]))
        a, b = F(args.left), F(args.right)
        width = F(args.width)
        result = {"coeffs_desc": list(map(int, reversed(p))), "a": str(a), "b": str(b),
                  "width": str(width), "scan": scan(p, a, b, args.cells),
                  "exact": isolate(p, a, b, width)}
    except (ValueError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
