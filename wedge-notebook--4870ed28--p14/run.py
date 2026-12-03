#!/usr/bin/env python3
"""Run and verify an editable exterior algebra notebook."""
import argparse
import json
import sys
from pathlib import Path

import explain
import oracle
import wedge


def unique(pairs):
    out = {}
    for key, v in pairs:
        if key in out:
            raise ValueError(f"JSON 字段重复 {key!r}")
        out[key] = v
    return out


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def product(names):
    return "∧".join(names) if names else "1"


def expression(terms):
    pieces = []
    for q, names in terms:
        coefficient = wedge.fraction(q)
        sign = "−" if coefficient < 0 else "+"
        magnitude = str(abs(coefficient))
        term = magnitude
        if names:
            term = ("" if magnitude == "1" else magnitude + " ") + product(names)
        pieces.append((sign, term))
    return " ".join((("" if sign == "+" else "−") if i == 0 else sign + " ") + v
                    for i, (sign, v) in enumerate(pieces)) or "0"


def trace_line(event):
    stage = event["stage"]
    if isinstance(stage, dict):
        if "collect" in stage:
            stage = "汇总 " + product(stage["collect"])
        else:
            stage = product(stage["origin"]) + " 代入 " + stage["substitute"]
    parts = [stage]
    if event.get("zero_row"):
        parts.append("该基的一次拉回为零")
    if "raw" in event:
        parts.append(expression([event["raw"]]))
    if "factors" in event:
        parts.append(" ∧ ".join("(" + expression([v]) + ")" for v in event["factors"]))
    if "repeated" in event:
        parts.append("重复 " + product(event["repeated"]) + " → 0")
    if "inversions" in event:
        parts.append(f"逆序数 {event['inversions']}")
    if "delta" in event:
        parts.append(f"{product(event['blade'])} [{event['before']} + ({event['delta']}) = {event['after']}]")
    if "keep" in event:
        parts.append(expression([[event["coefficient"], event["blade"]]]) +
                     (" 保留" if event["keep"] else " 滤除"))
    return "  ·  ".join(parts)



def show_coordinate(doc):
    name = product(doc["blade"])
    print(f"{doc['cell']} [{doc['space']}] · 基片 {name}")
    if not doc["contributions"]:
        print("  没有可贡献这一基片的输入项，系数为 0")
    for row in doc["contributions"]:
        if doc["op"] == "wedge":
            factors = " ∧ ".join("(" + expression([row[key]]) + ")" for key in ("left","right"))
            print(f"  {factors} · 逆序数 {row['swaps']} · 贡献 {row['delta']} · 累计 {row['subtotal']}")
        else:
            matrix = "[" + ", ".join("[" + ", ".join(r) + "]" for r in row["matrix"]) + "]"
            print(f"  来源 {product(row['origin'])} · 系数 {row['weight']}")
            print(f"    行按来源、列按 {name} · det({matrix}) = {row['minor']}")
            for event in row["products"]:
                print("    " + trace_line(dict(stage="末步展开", blade=doc["blade"], **event)))
            if not row["origin"]:
                print("    零次形式使用空子式，其行列式为 1")
            elif not row["products"]:
                print("    逐行代入后，没有乘积落到这一基片")
            print(f"    {row['weight']} × {row['minor']} = {row['delta']} · "
                  f"楔积代入 {row['trace_delta']} · 累计 {row['subtotal']}")
    print(f"系数合计 {doc['coefficient']} · 已与单元结果核对")


def verify(book, report, path):
    oracle.check(book, report)
    if path:
        stored = load(path)
        expected = report
        partial = isinstance(stored, dict) and stored.get("format") == explain.FORMAT
        if partial:
            expected = explain.coordinate(book, report, stored.get("cell"), stored.get("blade"))
        # Serialized comparison also distinguishes a JSON boolean from the number 1.
        if json.dumps(stored, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("已有证书与算本重放不一致")
        if partial:
            print(f"通过 · {expected['cell']} 的基片 {product(expected['blade'])} · "
                  f"{len(expected['contributions'])} 个来源与证书逐项一致")
            return
    events = sum(len(c["trace"]) for c in report["cells"])
    print(f"通过 · {len(report['cells'])} 个单元独立对拍，{events} 条轨迹" +
          ("与证书逐条一致" if path else "已生成"))


def main():
    parser = argparse.ArgumentParser(description="楔积演算本 · 有理数外代数与逐项核算")
    subs = parser.add_subparsers(dest="mode", required=True)
    calc = subs.add_parser("run", help="运行算本并输出结果或证书")
    calc.add_argument("book")
    mode = calc.add_mutually_exclusive_group()
    mode.add_argument("--trace", metavar="CELL", help="显示指定单元的每条运算")
    mode.add_argument("--json", action="store_true", help="输出含所有单元与轨迹的证书")
    check = subs.add_parser("verify", help="独立复算各单元，核对完整或单个基片的证书")
    check.add_argument("book")
    check.add_argument("certificate", nargs="?")
    inspect = subs.add_parser("explain", help="展开楔积或拉回结果的一个基片系数")
    inspect.add_argument("book")
    inspect.add_argument("cell")
    inspect.add_argument("blade", metavar="BASIS", nargs="*", help="按空间顺序输入基名，留空查询标量")
    inspect.add_argument("--json", action="store_true", help="输出这一基片的可核验证书")
    args = parser.parse_args()
    try:
        book = load(args.book)
        report = wedge.run(book)
        if args.mode == "verify":
            verify(book, report, args.certificate)
        elif args.mode == "explain":
            doc = explain.coordinate(book, report, args.cell, args.blade)
            if args.json:
                print(json.dumps(doc, ensure_ascii=False, indent=2))
            else:
                show_coordinate(doc)
        elif args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            cells = report["cells"]
            if args.trace:
                cells = [c for c in cells if c["id"] == args.trace]
                if not cells:
                    raise ValueError(f"找不到单元 {args.trace!r}")
            print(report["title"] or "楔积演算本")
            for cell in cells:
                print(f"{cell['id']} [{cell['space']}] = {expression(cell['terms'])}")
                if args.trace:
                    for event in cell["trace"]:
                        print("  " + trace_line(event))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        print(f"算本错误 · {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
