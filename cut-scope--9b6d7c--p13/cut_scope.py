#!/usr/bin/env python3
"""Command-line search debugger."""
import argparse
import json
import sys
from pathlib import Path
from horn import program, query
from solver import walk

def describe(event):
    kind = event["kind"]
    if kind == "end":
        summary = f'{event["status"]} · {event["answers"]} 个答案 · {event["steps"]} 步'
        return summary + (" · " + event["reason"] if "reason" in event else "")
    prefix = f'[{event["step"]:03}] '
    if kind == "call":
        selected = event["selected"] or "无匹配，失败"
        pending = " | ".join(event["pending"]) or "无"
        output = (prefix + f'C{event["call"]} ← C{event["parent"]} 调用 {event["goal"]} '
                + f'栈底界={event["boundary"]} 取 {selected}；待试 {pending}')
        for rejection in event.get("occurs_check", []):
            output += (f'\n      occurs-check 排除 K{rejection["clause"]}@{rejection["line"]}:'
                       f'{rejection["column"]}，变量 {rejection["variable"]}（C{rejection["scope"]}）将含自身')
        return output
    if kind == "cut":
        removed = " | ".join(event["removed"]) or "无"
        kept = " | ".join(event["kept"]) or "无"
        return (prefix + f'!@{event["line"]}:{event["column"]} 属于 C{event["owner"]} '
                + f'界={event["boundary"]}\n      移除 {removed}\n      保留 {kept}')
    if kind == "redo":
        return prefix + "回溯至 " + event["candidate"]
    binding = ", ".join(f"{k}={v}" for k, v in event["binding"].items()) or "true"
    output = prefix + f'答案 {event["index"]}  {binding}'
    if "proof" in event:
        if event["same_binding_as"] is not None:
            output += f' （与第 {event["same_binding_as"]} 解同值）'
        steps = " → ".join(event["proof"]) or "查询直接成功"
        output += "\n      证明 " + steps
    return output

def main(argv=None):
    ap = argparse.ArgumentParser(description="逐解执行微型 Horn 程序，查看 ! 的调用边界")
    ap.add_argument("file", type=Path, help="UTF-8 源文件")
    ap.add_argument("query", help="一个查询，例如 pick(X)")
    ap.add_argument("--limit", type=int, default=2000, help="搜索步数上限，默认 2000")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="输出完整 JSON 事件数组")
    mode.add_argument("--next", action="store_true", help="每个答案后按回车继续，q 结束")
    ap.add_argument("--trace", action="store_true", help="输出调用、选择与剪枝事件")
    ap.add_argument("--proofs", action="store_true", help="逐解打印成功使用的子句，标出先前同值答案")
    args = ap.parse_args(argv)
    try:
        clauses = program(args.file.read_text(encoding="utf-8"), args.file.name)
        goals, variables = query(args.query)
        stream = walk(clauses, goals, variables, args.limit, proofs=args.proofs)
        if args.json:
            events = list(stream)
            print(json.dumps(events, ensure_ascii=False, indent=2))
            return 3 if events[-1]["status"] == "truncated" else 0
        for event in stream:
            if args.trace or event["kind"] in ("answer", "end"):
                print(describe(event))
            if args.next and event["kind"] == "answer":
                print("回车取下一解，q 结束 > ", end="", file=sys.stderr, flush=True)
                response = sys.stdin.readline()
                if not response or response.strip().lower() == "q":
                    print("stopped · 已由读者结束枚举")
                    return 0
            if event.get("status") == "truncated":
                return 3
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
