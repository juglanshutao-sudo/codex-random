"""Trace or compare two Temperley–Lieb words from a terminal."""
import argparse
import json
from pathlib import Path
import sys

from algebra import identity, label, multiply, named_pairs, read_factor, width


def run_word(n, factors, side):
    if not isinstance(factors, list) or len(factors) > 256:
        raise ValueError(f"{side} 须为最多 256 个因子的列表")
    current = identity(n)
    total = 0
    steps = []
    for index, factor in enumerate(factors, 1):
        try:
            lower = read_factor(n, factor)
        except ValueError as error:
            raise ValueError(f"{side} 第 {index} 个因子 · {error}") from error
        product = multiply(n, current, lower)
        total += product.exponent
        walks = []
        for walk in product.walks:
            walks.append({
                "kind": "loop" if walk.closed else "path",
                "vertices": [label(n, v, "TMB") for v in walk.vertices],
                "edges": [f"{'U' if e < n else 'L'}{e % n + 1}" for e in walk.edges],
            })
        steps.append({"step": index, "factor": factor, "upper": named_pairs(n, current),
                      "lower": named_pairs(n, lower), "walks": walks, "loops_added": product.exponent,
                      "exponent": total, "pairs": named_pairs(n, product.diagram)})
        current = product.diagram
    return {"exponent": total, "pairs": named_pairs(n, current), "steps": steps}


def evaluate(data):
    if not isinstance(data, dict) or not {"n", "left"} <= data.keys() or data.keys() - {"n", "left", "right"}:
        raise ValueError("输入对象应含 n、left，可选 right，不能含其他字段")
    n = width(data["n"])
    out = {"n": n, "ring": "Z[delta]", "left": run_word(n, data["left"], "左式")}
    if "right" in data:
        right = out["right"] = run_word(n, data["right"], "右式")
        left = out["left"]
        out["same_pairs"] = left["pairs"] == right["pairs"]
        out["equal"] = out["same_pairs"] and left["exponent"] == right["exponent"]
    return out


def pairs_text(pairs):
    return "  ".join(f"{a}—{b}" for a, b in pairs)


def witness_text(walk):
    route = [walk["vertices"][0]]
    for edge, end in zip(walk["edges"], walk["vertices"][1:]):
        route.append(f"—{edge}→ {end}")
    return " ".join(route)


def scalar(k):
    return "1" if k == 0 else "δ" if k == 1 else f"δ^{k}"


def display(result):
    print(f"宽度 {result['n']}   ·   通用参数 ℤ[δ]")
    print("T 上端、M 接缝、B 下端；U/L 分别是上图/下图从 1 编号的弧。")
    for key, title in [("left", "左式"), ("right", "右式")]:
        if key not in result:
            continue
        word = result[key]
        print(f"\n{title}   {' · '.join(s['factor'] if isinstance(s['factor'], str) else '配对图' for s in word['steps']) or '单位图'}")
        for step in word["steps"]:
            print(f"  第 {step['step']} 步    接缝闭圈 +{step['loops_added']}    累计系数 {scalar(step['exponent'])}")
            for walk in step["walks"]:
                print("    " + ("闭圈 " if walk["kind"] == "loop" else "通路 ") + witness_text(walk))
            print("    外部配对  " + pairs_text(step["pairs"]))
        print(f"  结果  {scalar(word['exponent'])} × [{pairs_text(word['pairs'])}]")
    if "equal" in result:
        print("\n" + ("两式相等。" if result["equal"] else "两式不等。"))
        if result["same_pairs"]:
            print(f"外部配对相同。左式 δ 次数 {result['left']['exponent']}，右式 δ 次数 {result['right']['exponent']}。")
        else:
            print("外部配对不同。")


def main():
    p = argparse.ArgumentParser(description="叠放平面配对图，逐边追踪接缝闭圈。")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--n", type=int, help="宽度，1–64")
    source.add_argument("--input", type=Path, help="读取 JSON 案例")
    p.add_argument("--left", help="左式，如 'e1 e2 e1'；空字符串表示单位图")
    p.add_argument("--right", help="可选的第二个词")
    p.add_argument("--json", action="store_true", help="输出可复走的完整 JSON 证书")
    args = p.parse_args()
    try:
        if args.input is not None:
            if args.left is not None or args.right is not None:
                p.error("--input 与 --left、--right 分开使用")
            data = json.loads(args.input.read_text(encoding="utf-8"))
        else:
            if args.left is None:
                p.error("--n 需要 --left；用 --left '' 表示空词")
            data = {"n": args.n, "left": args.left.split()}
            if args.right is not None:
                data["right"] = args.right.split()
        result = evaluate(data)
    except (ValueError, OSError) as error:
        p.exit(2, f"输入错误 · {error}\n")
    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        display(result)


if __name__ == "__main__":
    main()
