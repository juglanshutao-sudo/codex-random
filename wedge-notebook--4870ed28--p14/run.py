#!/usr/bin/env python3
"""Run and verify an editable exterior algebra notebook."""
import argparse
import json
import sys
from pathlib import Path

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
        sign = "−" if q.startswith("-") else "+"
        magnitude = q.lstrip("-")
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


def main():
    parser = argparse.ArgumentParser(description="楔积演算本 · 有理数外代数与逐项核算")
    subs = parser.add_subparsers(dest="mode", required=True)
    calc = subs.add_parser("run", help="运行算本并输出结果或证书")
    calc.add_argument("book")
    mode = calc.add_mutually_exclusive_group()
    mode.add_argument("--trace", metavar="CELL", help="显示指定单元的每条运算")
    mode.add_argument("--json", action="store_true", help="输出含所有单元与轨迹的证书")
    verify = subs.add_parser("verify", help="按子式独立复算各单元，并可核对已有证书")
    verify.add_argument("book")
    verify.add_argument("certificate", nargs="?")
    args = parser.parse_args()
    try:
        book = load(args.book)
        report = wedge.run(book)
        if args.mode == "verify":
            oracle.check(book, report)
            if args.certificate:
                # Canonical JSON distinguishes a JSON boolean from the number 1.
                dump = lambda obj: json.dumps(obj, sort_keys=True, ensure_ascii=False)
                if dump(load(args.certificate)) != dump(report):
                    raise ValueError("已有证书与算本重放不一致")
            events = sum(len(c["trace"]) for c in report["cells"])
            print(f"通过 · {len(report['cells'])} 个单元独立对拍，{events} 条轨迹" +
                  ("与证书逐条一致" if args.certificate else "已生成"))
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
