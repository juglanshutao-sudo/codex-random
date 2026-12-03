"""Validate saved monomial certificates by reading the claimed edge walks."""
import argparse
import json
from pathlib import Path

from algebra import identity, named_pairs, read_factor, width


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys), "记录字段不完整或含未知字段")


def expect(actual, expected, detail):
    require(type(actual) is type(expected) and actual == expected, detail)


def check_step(n, step, previous, index, accumulated):
    fields(step, ("step", "factor", "upper", "lower", "walks", "loops_added", "exponent", "pairs"))
    expect(step["step"], index, "步序错误")
    expect(step["upper"], previous, "上图与前一步的外部配对不符")
    lower = named_pairs(n, read_factor(n, step["factor"]))
    expect(step["lower"], lower, "下图与声明因子不符")
    arcs = {}
    for prefix, pairs, old in [("U", previous, "B"), ("L", lower, "T")]:
        for i, pair in enumerate(pairs, 1):
            arcs[f"{prefix}{i}"] = {v.replace(old, "M") for v in pair}
    remaining = set(arcs)
    exterior = []
    loops = 0
    require(isinstance(step["walks"], list), "缺少路径列表")
    for j, walk in enumerate(step["walks"], 1):
        try:
            fields(walk, ("edges", "vertices", "kind"))
            edges, vertices = walk["edges"], walk["vertices"]
            require(isinstance(edges, list) and isinstance(vertices, list) and edges
                    and len(edges) + 1 == len(vertices), "边与顶点数量不符")
            require(all(isinstance(v, str) for v in vertices), "顶点标签错误")
            for edge, start, end in zip(edges, vertices, vertices[1:]):
                require(isinstance(edge, str) and edge in remaining, f"边号 {edge!r} 重复或不存在")
                require(arcs[edge] == {start, end}, f"{edge} 不能连接 {start} 与 {end}")
                remaining.remove(edge)
            if vertices[0] == vertices[-1]:
                expect(walk["kind"], "loop", "返回起点的路径标记有误")
                require(all(v.startswith("M") for v in vertices), "闭圈经过外端")
                loops += 1
            else:
                expect(walk["kind"], "path", "未闭合路径标记有误")
                require(all(v[0] in "TB" for v in (vertices[0], vertices[-1])), "通路须止于两个外端")
                require(all(v.startswith("M") for v in vertices[1:-1]), "通路中途经过外端")
                exterior.append([vertices[0], vertices[-1]])
        except ValueError as error:
            raise ValueError(f"第 {j} 条路线 · {error}") from error
    require(not remaining, "漏走边 " + ", ".join(sorted(remaining)))
    expect(step["loops_added"], loops, f"眼前闭圈数应为 {loops}")
    exponent = accumulated + loops
    expect(step["exponent"], exponent, f"累计 δ 次数应为 {exponent}")
    pairs = named_pairs(n, read_factor(n, exterior))
    expect(step["pairs"], pairs, "外部配对与通路端点不符")
    return pairs, exponent


def check(cert, source=None):
    require(isinstance(cert, dict), "证书须为对象")
    sides = ["left", "right"] if "right" in cert else ["left"]
    fields(cert, ["n", "ring", *sides] + (["equal", "same_pairs"] if len(sides) == 2 else []))
    n = width(cert["n"])
    expect(cert["ring"], "Z[delta]", "参数环应为 Z[delta]")
    if source is not None:
        fields(source, ["n", *sides])
        expect(source["n"], n, "证书宽度与原题不符")
    summary = []
    for side in sides:
        word = cert[side]
        fields(word, ("exponent", "pairs", "steps"))
        steps = word["steps"]
        require(isinstance(steps, list) and len(steps) <= 256, "步列表应含 0–256 项")
        pairs, exponent = named_pairs(n, identity(n)), 0
        if source is not None:
            require(isinstance(source[side], list) and len(source[side]) == len(steps), f"{side} 词长与原题不符")
        for i, step in enumerate(steps, 1):
            try:
                pairs, exponent = check_step(n, step, pairs, i, exponent)
                if source is not None:
                    target = named_pairs(n, read_factor(n, source[side][i - 1]))
                    expect(step["lower"], target, "因子与原题不符")
            except ValueError as error:
                raise ValueError(f"{side} 第 {i} 步 · {error}") from error
        expect(word["pairs"], pairs, f"{side} 最终配对错误")
        expect(word["exponent"], exponent, f"{side} 最终 δ 次数应为 {exponent}")
        summary.append(f"{side} 共 {len(steps)} 步，闭圈总数 {exponent}")
    if len(sides) == 2:
        left, right = cert["left"], cert["right"]
        same = left["pairs"] == right["pairs"]
        expect(cert["same_pairs"], same, "外部配对比较错误")
        expect(cert["equal"], same and left["exponent"] == right["exponent"], "通用等值判定错误")
    return summary


def main():
    p = argparse.ArgumentParser(description="复走已有 JSON 证书中的每条边，核对接缝、系数与等值结论。")
    p.add_argument("certificate", type=Path)
    p.add_argument("--input", type=Path, help="与独立提供的原题绑定")
    args = p.parse_args()
    try:
        cert = json.loads(args.certificate.read_text(encoding="utf-8"))
        source = None
        if args.input is not None:
            source = json.loads(args.input.read_text(encoding="utf-8"))
            require(isinstance(source, dict), "原题须为对象")
        result = check(cert, source)
    except (ValueError, OSError) as error:
        p.exit(2, f"证书校验失败 · {error}\n")
    print(("原题与证书相符" if args.input else "证书内部一致") + " · " + "；".join(result))


if __name__ == "__main__":
    main()
