#!/usr/bin/env python3
"""CLI for the critical-pair laboratory."""
import argparse
import json
import sys
from pathlib import Path

from rewrite import check, read_rules, word_report


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("预算须为正整数")
    return number


def shown(word):
    return json.dumps(word, ensure_ascii=False)


def route(start, path):
    return shown(start) + "".join(
        f' —[{shown(step["rule"])} @ {step["at"]}]→ {shown(step["to"])}' for step in path
    )


def readable(report):
    labels = {"unique": "唯一正规形", "multiple": "多个正规形", "unknown": "未知",
              "confluent": "合流", "nonconfluent": "不合流", "joined": "汇合",
              "separated": "不可汇合", "coincident": "同位", "overlap": "交叠",
              "inclusion": "包含"}
    print(f'结论　{labels[report["status"]]}　每路状态预算 {report["limit"]}')
    if report["mode"] == "word":
        print(f'已发现 {report["seen"]} 个词，穷尽搜索：{report["complete"]}')
        for form in report["forms"]:
            print("  " + route(report["word"], form["path"]))
        return
    print(f'临界分叉 {len(report["peaks"])} 处')
    for i, peak in enumerate(report["peaks"], 1):
        print(f'{i}. {labels[peak["kind"]]}　{labels[peak["status"]]}')
        for path in peak["paths"]:
            print("  " + route(peak["source"], path))
        if peak["status"] == "unknown":
            print(f'  两路已发现词数 {peak["seen"]}，穷尽标志 {peak["complete"]}')


def load(path):
    raw = sys.stdin.buffer.read().decode("utf-8") if path == "-" else Path(path).read_text(encoding="utf-8")
    def strict_object(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"JSON 对象重复字段 {key!r}")
            data[key] = value
        return data
    return json.loads(raw, object_pairs_hook=strict_object)


def main():
    parser = argparse.ArgumentParser(description="改写歧路 · 长度下降字符串重写检查")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, help_text in [("check", "检查规则系统的合流性"), ("word", "列出指定词可到达的正规形")]:
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("rules", help="UTF-8 JSON 规则文件，- 为标准输入")
        if name == "word":
            cmd.add_argument("word", help="待约化的词，可为引号内空串")
        cmd.add_argument("--limit", type=positive, default=10000, help="每路最多记录的不同词数，含起点")
        cmd.add_argument("--json", action="store_true", help="导出含规则位置与中间词的 JSON")
    args = parser.parse_args()
    try:
        rules = read_rules(load(args.rules))
        result = check(rules, args.limit) if args.cmd == "check" else word_report(args.word, rules, args.limit)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            readable(result)
        return {"confluent": 0, "unique": 0, "nonconfluent": 1,
                "multiple": 1, "unknown": 3}[result["status"]]
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f"输入错误　{err}\n")


if __name__ == "__main__":
    sys.exit(main())
