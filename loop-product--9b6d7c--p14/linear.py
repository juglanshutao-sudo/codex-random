"""Sparse products of planar pairing diagrams over Z[delta]."""
import argparse
import json
from pathlib import Path
import re
import sys

from algebra import identity, multiply, named_pairs, read_factor, width


def read_polynomial(value):
    if type(value) is int:
        return {0: value} if value else {}
    if not isinstance(value, dict):
        raise ValueError("coefficient 应为整数或次数到整数的对象")
    out = {}
    for key, coefficient in value.items():
        if not isinstance(key, str) or not re.fullmatch(r"0|[1-9][0-9]*", key) or type(coefficient) is not int:
            raise ValueError("系数对象应使用非负十进制次数和整数系数，如 {\"2\":-3}")
        if coefficient:
            out[int(key)] = coefficient
    return out


def add(target, source):
    for power, coefficient in source.items():
        value = target.get(power, 0) + coefficient
        if value:
            target[power] = value
        else:
            target.pop(power, None)


def times(a, b, loops):
    result = {}
    for i, x in a.items():
        for j, y in b.items():
            add(result, {i + j + loops: x * y})
    return result


def encode(poly):
    return {str(power): poly[power] for power in sorted(poly)}


def pretty(poly):
    terms = []
    for key in sorted(poly, key=int, reverse=True):
        degree = int(key)
        value = poly[key]
        if degree == 0:
            term = str(abs(value))
        else:
            term = "" if abs(value) == 1 else str(abs(value))
            term += "δ" if degree == 1 else f"δ^{degree}"
        sign = " − " if value < 0 else " + "
        if not terms:
            sign = "−" if value < 0 else ""
        terms.append(sign + term)
    return "".join(terms) or "0"


def read_sum(n, terms):
    if not isinstance(terms, list) or len(terms) > 32:
        raise ValueError("每个和式应为最多 32 项的数组")
    sparse, origins = {}, []
    for i, term in enumerate(terms, 1):
        try:
            if not isinstance(term, dict) or set(term) != {"coefficient", "word"}:
                raise ValueError("每项需要 coefficient 和 word")
            coeff = read_polynomial(term["coefficient"])
            word = term["word"]
            if not isinstance(word, list) or len(word) > 256:
                raise ValueError("word 应为最多 256 个因子的数组")
            diagram, loops = identity(n), 0
            for j, raw in enumerate(word, 1):
                try:
                    step = multiply(n, diagram, read_factor(n, raw))
                except ValueError as error:
                    raise ValueError(f"词的第 {j} 个因子 · {error}") from error
                diagram, loops = step.diagram, loops + step.exponent
            adjusted = {k + loops: v for k, v in coeff.items()}
            add(sparse.setdefault(diagram, {}), adjusted)
            origins.append({"term": i, "word": word, "coefficient": encode(coeff), "word_loops": loops,
                            "pairs": named_pairs(n, diagram), "contribution": encode(adjusted)})
        except ValueError as error:
            raise ValueError(f"第 {i} 项 · {error}") from error
    return sparse, origins


def records(n, sparse):
    return [{"pairs": named_pairs(n, d), "coefficient": encode(p)} for d, p in sorted(sparse.items())]


def evaluate(data):
    if not isinstance(data, dict) or set(data) != {"n", "factors"}:
        raise ValueError("输入对象须含 n 与 factors")
    n = width(data["n"])
    factors = data["factors"]
    if not isinstance(factors, list) or len(factors) > 16:
        raise ValueError("factors 应为最多 16 个和式的数组")
    acc = {identity(n): {0: 1}}
    steps = []
    expansions = 0
    for stage, terms in enumerate(factors, 1):
        try:
            input_groups, origins = read_sum(n, terms)
        except ValueError as error:
            raise ValueError(f"和式 {stage} · {error}") from error
        lower = {d: p for d, p in input_groups.items() if p}
        expansions += len(acc) * len(lower)
        if expansions > 4096:
            raise ValueError(f"第 {stage} 次展开超出本次运行 4096 个基图乘积的记录上限")
        groups, contributions = {}, {}
        for i, (a, x) in enumerate(sorted(acc.items()), 1):
            for j, (b, y) in enumerate(sorted(lower.items()), 1):
                step = multiply(n, a, b)
                coeff = times(x, y, step.exponent)
                add(groups.setdefault(step.diagram, {}), coeff)
                contributions.setdefault(step.diagram, []).append({
                    "upper": i, "lower": j, "loops": step.exponent, "coefficient": encode(coeff)})
        evidence = [{"pairs": named_pairs(n, d), "summands": contributions[d],
                     "coefficient": encode(poly)} for d, poly in sorted(groups.items())]
        steps.append({"stage": stage, "input_terms": origins, "upper_basis": records(n, acc),
                      "lower_basis": records(n, lower),
                      "input_cancelled": [named_pairs(n, d) for d, p in sorted(input_groups.items()) if not p],
                      "groups": evidence})
        acc = {d: p for d, p in groups.items() if p}
    return {"n": n, "ring": "Z[delta]", "steps": steps, "result": records(n, acc)}


def display(output):
    def pairs(d):
        return " ".join(f"{a}—{b}" for a, b in d)
    print(f"宽度 {output['n']}   ·   通用参数 ℤ[δ]")
    for step in output["steps"]:
        print(f"\n展开第 {step['stage']} 个和式")
        for item in step["input_terms"]:
            print(f"  输入项 {item['term']}   {pretty(item['coefficient'])}，词内闭圈 {item['word_loops']}，"
                  f"贡献 {pretty(item['contribution'])} × [{pairs(item['pairs'])}]")
        for vanished in step["input_cancelled"]:
            print(f"  输入合并为零   [{pairs(vanished)}]")
        for side, title in [("upper_basis", "上"), ("lower_basis", "下")]:
            for i, item in enumerate(step[side], 1):
                print(f"    {title} {i}   ({pretty(item['coefficient'])}) × [{pairs(item['pairs'])}]")
        if not step["groups"]:
            print("  此步乘以零，或上一步已得零。")
        for group in step["groups"]:
            print(f"  [{pairs(group['pairs'])}]")
            for term in group["summands"]:
                print(f"    上 {term['upper']} × 下 {term['lower']}，接缝闭圈 {term['loops']}，"
                      f"贡献 {pretty(term['coefficient'])}")
            print(f"    合计 {pretty(group['coefficient'])}" + ("（完全相消）" if not group["coefficient"] else ""))
    print("\n结果")
    if not output["result"]:
        print("  0")
    for term in output["result"]:
        print(f"  ({pretty(term['coefficient'])}) × [{pairs(term['pairs'])}]")


def main():
    p = argparse.ArgumentParser(description="在 ℤ[δ] 上展开平面配对图的线性组合，逐项查看相消。")
    p.add_argument("input", type=Path, help="各和式按自上而下顺序放在 factors 中")
    p.add_argument("--json", action="store_true", help="输出逐项贡献表与规范结果")
    args = p.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        output = evaluate(data)
    except (ValueError, OSError) as error:
        p.exit(2, f"输入错误 · {error}\n")
    if args.json:
        json.dump(output, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        display(output)


if __name__ == "__main__":
    main()
