#!/usr/bin/env python3
import argparse
import json
import sys

from check import verify
from data import read_json
from place import place


def show(value):
    return json.dumps(value, ensure_ascii=True)


def replay(obj, report):
    summary = verify(obj, report)
    for n, step in enumerate(report["steps"], 1):
        print(f"#{n} 申请 {show(step['key'])} · 搬迁 {len(step['moves'])} 次")
        for move in step["moves"]:
            print(f"  {show(move['key'])}  {move['from']} → {move['to']}")
        print(f"  {show(step['key'])} 入槽 {step['to']}")
    if failed := report["failure"]:
        proof = failed["component"]
        print(f"拒收 {show(failed['key'])} · {len(proof['keys'])} 个键只能使用 "
              f"{len(proof['slots'])} 个槽，缺 {proof['deficit']} 槽")
        print(f"  键 {show(proof['keys'])}  地址 {show(proof['slots'])}")
    print(f"终表 {show(report['table'])}")
    print(f"未尝试 {show(report['unattempted'])}")
    print(f"重放通过 · 已放 {summary['inserted']}/{summary['slots']} · 搬迁 {summary['relocations']} 次")


def main():
    parser = argparse.ArgumentParser(description="双槽迁居：重放固定候选地址的插入过程")
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd, help_text in [("place", "产生 JSON 轨迹和证书"), ("check", "独立校验轨迹和证书"),
                           ("replay", "逐次显示已经校验的搬迁")]:
        sub = commands.add_parser(cmd, help=help_text)
        sub.add_argument("input", help="输入 JSON 文件，- 为标准输入")
        if cmd != "place":
            sub.add_argument("report", help="place 生成的 JSON 文件，- 为标准输入")
    args = parser.parse_args()
    try:
        obj = read_json(args.input)
        if args.cmd == "place":
            result = place(obj)
        else:
            report = read_json(args.report)
            if args.cmd == "replay":
                replay(obj, report)
                return 0
            result = verify(obj, report)
        print(json.dumps(result, indent=2, ensure_ascii=True))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
