"""Command-line rational recurrence workbook."""
import argparse
import ast
from fractions import Fraction
import json
import re
import sys
from pathlib import Path

import sympy as sp

from engine import n, poly, solve, Unsupported

BASE = Path(__file__).resolve().parent


def expression(source):
    if len(source) > 256:
        raise Unsupported("表达式超过 256 字符")
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError) as err:
        raise Unsupported("表达式语法错误") from err
    if len(list(ast.walk(tree))) > 90:
        raise Unsupported("运算符太多")

    def parse(node):
        if isinstance(node, ast.Name) and node.id == "n":
            return n
        if isinstance(node, ast.Constant) and type(node.value) is int and node.value.bit_length() <= 128:
            return sp.Integer(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            arg = parse(node.operand)
            return -arg if isinstance(node.op, ast.USub) else arg
        if not isinstance(node, ast.BinOp):
            raise Unsupported("仅支持有理数、n 与四则运算及整数次幂")
        left, right = parse(node.left), parse(node.right)
        if isinstance(node.op, ast.Add):
            value = left + right
        elif isinstance(node.op, ast.Sub):
            value = left - right
        elif isinstance(node.op, ast.Mult):
            value = left * right
        elif isinstance(node.op, ast.Div) and right != 0:
            value = left / right
        elif isinstance(node.op, ast.Pow) and right.is_Integer and abs(right) <= 12 and (left != 0 or right >= 0):
            value = left ** right
        else:
            raise Unsupported("除数为零、指数越界或不支持的运算")
        value = sp.cancel(value)
        for elt in value.as_numer_denom():
            p = poly(elt)
            if p.degree() > 12 or any(int(abs(x)).bit_length() > 256 for x in p.all_coeffs()):
                raise Unsupported("中间分子分母超出次数 12 或系数 256 位限制")
        return value

    return parse(tree.body)


def bounded(x):
    if max(int(x.p).bit_length(), int(x.q).bit_length()) > 12000:
        raise Unsupported("精确数值超过 12000 位二进制长度")
    return x


def evaluator(expr):
    p, q = map(poly, sp.cancel(expr).as_numer_denom())

    def at(k):
        den = q.eval(k)
        return None if den == 0 else p.eval(k) / den

    return at


def finite(report, ratio, lower, upper, first):
    if upper < lower or upper - lower >= 1000:
        raise Unsupported("需要闭区间，长度为 1 到 1000")
    if max(abs(lower), abs(upper)).bit_length() > 64:
        raise Unsupported("端点超过 64 位")
    first = first.strip()
    if len(first) > 256:
        raise Unsupported("首项过长")
    try:
        seed = Fraction(first)
        if any(c not in '0123456789+-/' for c in first):
            raise ValueError
    except (ValueError, ZeroDivisionError) as err:
        raise Unsupported("首项使用整数或 p/q") from err
    term = sp.Rational(seed.numerator, seed.denominator)
    total = sp.Integer(0)
    step = evaluator(ratio)
    proof = report.get("proof")
    R = None
    if proof:
        def decode(arr):
            return sum(sp.Rational(s)*n**i for i, s in enumerate(arr))
        multi = proof["multiplier"]
        R = evaluator(decode(multi["num"]) / decode(multi["den"]))

    base = dict(lower=lower, upper=upper, first=str(term))
    poles = []
    for k in range(lower, upper+1):
        if R and R(k) is None:
            poles.append(k)
        total = bounded(total+term)
        if k != upper:
            factor = step(k)
            if factor is None:
                return dict(base, status="singular_recurrence", blocked_index=k,
                            reason="相邻项比有极点，输入不能确定下一项")
            term = bounded(term*factor)
    if not R or poles:
        return dict(base, status="direct_only", direct_sum=str(total), multiplier_poles=poles,
                    reason="乘子在所需区间有极点" if poles else "没有有理乘子")
    # G(U+1) = (1+R(U))*t(U) by the recurrence as a rational identity.
    # This inward endpoint needs no evaluation of t(U+1) or of r(U).
    start = bounded(R(lower) * sp.Rational(seed.numerator, seed.denominator))
    end = bounded((R(upper)+1)*term)
    delta = bounded(end-start)
    if delta != total:
        raise ArithmeticError("端点与逐项和不一致")
    return dict(base, status="verified", G_lower=str(start), G_after_upper=str(end),
                last_term=str(term), endpoint_sum=str(delta), direct_sum=str(total))


def run(ratio, interval=None, first=None):
    try:
        r = expression(ratio)
        report = solve(r)
    except Unsupported as err:
        return dict(status="unsupported", reason=str(err))
    if interval is not None:
        try:
            if first is None:
                raise Unsupported("求区间和需要 --first 指定左端首项")
            report["interval"] = finite(report, r, *interval, first)
        except Unsupported as err:
            report["interval"] = dict(status="unsupported", reason=str(err))
    elif first is not None:
        report["interval"] = dict(status="unsupported", reason="首项需要配合 --range")
    return report


def main():
    parser = argparse.ArgumentParser(description="望远镜求和簿 · 精确有理证书")
    commands = parser.add_subparsers(dest="action", required=True)
    s = commands.add_parser("solve", help="求证书，并可核对闭区间和")
    s.add_argument("ratio", help="t(n+1)/t(n)，例如 '(n+1)^2/n'")
    s.add_argument("--range", nargs=2, type=int, metavar=("L", "U"))
    s.add_argument("--first", help="t(L) 的精确值")
    commands.add_parser("demo", help="运行内置算例")
    # argparse recognizes signed integers but mistakes "-2/3" and "-n" for flags.
    # Whitespace protects arithmetic tokens; both input parsers accept it.
    argv = [" " + arg if arg != "--" and re.fullmatch(r"-[n0-9 /()*+^\-]+", arg) else arg
            for arg in sys.argv[1:]]
    args = parser.parse_args(argv)
    if args.action == "demo":
        for case in json.loads((BASE/"examples/cases.json").read_text()):
            record = run(case["ratio"], case["range"], case["first"])
            result = record.get("interval", {})
            print(f'{case["name"]}\n  r(n) = {case["ratio"]}    {record["status"]}')
            if "R" in record:
                print(f'  R(n) = {record["R"]}    r(n)R(n+1) − R(n) = 1')
            print(f'  n = {case["range"]}, 首项 {case["first"]}    {result.get("status")}  '
                  f'{result.get("direct_sum", result.get("reason", ""))}\n')
        return 0
    record = run(args.ratio, args.range, args.first)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 2 if "unsupported" in (record["status"], record.get("interval", {}).get("status")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
