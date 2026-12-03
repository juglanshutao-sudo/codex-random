"""Compare Euler and direct truncation at identical term budgets."""
import argparse
import json
import math
import sys
from decimal import Decimal, localcontext
from fractions import Fraction as F

METHODS = ("direct", "euler")
LABEL = {"direct": "普通", "euler": "Euler", "tie": "并列"}


class ReferenceOrder:
    """Compare the true sum against rational cutoffs using closed enclosures."""
    def __init__(self, q, family):
        if family == "geom":
            self.lower = self.upper = 1 / (1 + q)
            return
        # S = 2/q * atanh(q/(2+q)). All terms are positive and the
        # ratio of successive terms is strictly less than z**2.
        z = q / (2 + q)
        self.ratio = z*z
        self.odd = 1
        self.power = 2 / (2 + q)
        self.lower = F(0)
        self.upper = self.power / (1 - self.ratio)

    def compare(self, cutoff):
        """Return sign(S - cutoff). For log, each rational endpoint is strict."""
        while self.lower < cutoff < self.upper:
            self.lower += self.power / self.odd
            self.power *= self.ratio
            self.odd += 2
            self.upper = self.lower + self.power / (self.odd * (1 - self.ratio))
        if self.lower == self.upper:
            return (self.lower > cutoff) - (self.lower < cutoff)
        return 1 if cutoff <= self.lower else -1

    def compare_distance(self, a, b):
        """Sign of |a-S| - |b-S|, using the midpoint as the only cutoff."""
        if a == b:
            return 0
        mid_order = self.compare((a + b) / 2)
        return -mid_order if a > b else mid_order

    def within(self, estimate, tolerance):
        return self.compare(estimate - tolerance) >= 0 and self.compare(estimate + tolerance) <= 0

    def winner(self, estimates):
        comparison = self.compare_distance(estimates["direct"], estimates["euler"])
        if comparison == 0:
            return "tie"
        return "direct" if comparison < 0 else "euler"


def sci(value):
    with localcontext() as ctx:
        ctx.prec = 16
        return format(Decimal(value.numerator) / Decimal(value.denominator), ".8E") if value else "0"


def ratio(errors):
    a, b = (abs(errors[method]) for method in METHODS)
    if not a:
        return "∞" if b else "未定义（两者均为零）"
    return sci(b / a)


def truth_value(q, family, n):
    if family == "geom":
        return 1 / (1 + q), 0
    # Direct error can be as small as q**n/(2*(n+1)).
    # Euler error integrates a neighbourhood of x=0, and decays near 2**-n/n.
    with localcontext() as ctx:
        ctx.prec = 80 + (n + 2) * max(1, math.ceil(-math.log10(q)))
        value = Decimal(q.numerator) / Decimal(q.denominator)
        return F((1 + value).ln() / value), ctx.prec


def next_euler(edge, term):
    """Extend the right edge one column, yielding (-Delta)^j a_0."""
    for order, previous in enumerate(edge):
        edge[order], term = term, previous - term
    edge.append(term)
    return term


def analyse(q, family, n, tolerance=None):
    if not 0 < q < 1 or max(q.numerator, q.denominator) > 10**12:
        raise ValueError("q 须在 (0,1)，约分后的分子分母各不超过 10^12")
    if family not in ("geom", "log") or not 1 <= n <= 128:
        raise ValueError("请选择 geom 或 log；项数范围为 1–128")
    if tolerance is not None and tolerance <= 0:
        raise ValueError("容差须为正数")
    if sys.float_info.radix != 2 or sys.float_info.mant_dig != 53 or sys.float_info.max_exp != 1024:
        raise ValueError("实验需要 IEEE 754 binary64")
    truth, digits = truth_value(q, family, n)
    exact = dict.fromkeys(METHODS, F(0))
    binary = dict.fromkeys(METHODS, 0.0)
    edges = [], []
    order = ReferenceOrder(q, family)
    previous_value = {}
    first_stall = dict.fromkeys(METHODS)
    first_flat = dict.fromkeys(METHODS)
    first_tol = dict.fromkeys(METHODS)
    mismatch = None
    rows = []
    for j in range(n):
        k = j + 1
        term = q**j if family == "geom" else q**j / k
        ft = float(term)
        sign = (-1)**j
        exact["direct"] += sign * term
        binary["direct"] += sign * ft
        exact["euler"] += next_euler(edges[0], term) / 2**k
        binary["euler"] += math.ldexp(next_euler(edges[1], ft), -k)
        trunc = {m: exact[m] - truth for m in METHODS}
        rounding = {m: F(binary[m]) - exact[m] for m in METHODS}
        estimates = {m: F(binary[m]) for m in METHODS}
        total = {m: trunc[m] + rounding[m] for m in METHODS}
        details = {}
        for m in METHODS:
            if j and first_stall[m] is None and order.compare_distance(estimates[m], previous_value[m]) >= 0:
                first_stall[m] = k
            if j and binary[m] == previous_value[m] and first_flat[m] is None:
                first_flat[m] = k
            if tolerance is not None and first_tol[m] is None and order.within(estimates[m], tolerance):
                first_tol[m] = k
            previous_value[m] = estimates[m]
            exact_residual = str(trunc[m]) if family == "geom" else f"{exact[m]} - ln(1+({q}))/({q})"
            details[m] = dict(rational=str(exact[m]), binary64=repr(binary[m]),
                              trunc=sci(trunc[m]), trunc_exact=exact_residual,
                              rounding=sci(rounding[m]), rounding_exact=str(rounding[m]),
                              total=sci(total[m]))
        tr_winner, fp_winner = order.winner(exact), order.winner(estimates)
        if tr_winner != fp_winner and mismatch is None:
            mismatch = k
        rows.append(dict(n=k, terms=k, direct_differences=0, euler_differences=j*k//2,
                         **details, trunc_winner=tr_winner, binary_winner=fp_winner,
                         trunc_ratio=ratio(trunc), binary_ratio=ratio(total)))
    return dict(family=family, q=str(q), reference_digits=digits, rows=rows,
                first_nonimprovement=first_stall, first_unchanged=first_flat,
                first_ranking_difference=mismatch, tolerance=str(tolerance) if tolerance else None,
                first_within_tolerance=first_tol)


def main():
    parser = argparse.ArgumentParser(description="比较相同 N 项的普通交错和与 Euler 变换")
    parser.add_argument("--q", default="4/5", help="十进小数或分数，0 < q < 1")
    parser.add_argument("--family", choices=["geom", "log"], default="geom")
    parser.add_argument("--n", type=int, default=64, help="单次预算或容差搜索上限")
    parser.add_argument("--tol", help="以绝对总误差为准，给出首次达标项数")
    parser.add_argument("--json", action="store_true", help="导出从 1 至 N 的完整记录")
    args = parser.parse_args()
    try:
        result = analyse(F(args.q), args.family, args.n, F(args.tol) if args.tol is not None else None)
    except (ValueError, ZeroDivisionError) as err:
        parser.error(str(err))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    row = result["rows"][-1]
    print(f"{args.family}   q = {result['q']}   N = {row['n']}   差分次数 普通 0 / Euler {row['euler_differences']}")
    print("方法   binary64             截断 (A−S)       舍入 (fl−A)       总误差 (fl−S)")
    for m in METHODS:
        d = row[m]
        print(f"{LABEL[m]:<5} {d['binary64']:<20} {d['trunc']:>16} {d['rounding']:>16} {d['total']:>16}")
    print(f"绝对误差比 Euler/普通    截断 {row['trunc_ratio']}（{LABEL[row['trunc_winner']]}）    binary64 {row['binary_ratio']}（{LABEL[row['binary_winner']]}）")
    for key, label in [("first_nonimprovement", "首次总误差未下降"), ("first_unchanged", "首次浮点和未变")]:
        print(label, "  ".join(f"{LABEL[m]} {result[key][m] or '范围内无'}" for m in METHODS))
    print("首次实测排序偏离截断排序", result["first_ranking_difference"] or "范围内无")
    if args.tol:
        print("首次达容差", "  ".join(f"{LABEL[m]} {result['first_within_tolerance'][m] or '范围内未达'}" for m in METHODS))


if __name__ == "__main__":
    main()
