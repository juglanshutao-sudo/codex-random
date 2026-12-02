"""CLI for 空值演算室."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

from checker import check
from grammar import InputError


def reject_duplicate(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise InputError(f"JSON 键重复：{k}")
        result[k] = v
    return result


def load_case(path):
    if path == "-":
        raw = sys.stdin.buffer.read(1048577)
    else:
        with Path(path).open("rb") as stream:
            raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise InputError("案例文件超过 1 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicate)


def tree_lines(trace, depth=0):
    value = trace["value"]
    if trace["op"] in ("LITERAL", "COLUMN"):
        value = json.dumps(value, ensure_ascii=False)
    yield f"{'  ' * depth}{trace['text']} → {value}"
    for child in trace["children"]:
        yield from tree_lines(child, depth + 1)


def display(report):
    if report["title"]:
        print(report["title"])
    print(f"已检查声明域全部 {report['domain_rows']} 行")
    context = report["context"]
    if context["predicate"] is not None:
        print(f"前置 WHERE {context['predicate']}：保留 {context['true']} 行，"
              f"FALSE 滤除 {context['false']} 行，UNKNOWN 滤除 {context['unknown']} 行")
    for key, label in (("expression", "表达式"), ("where", "WHERE 选行")):
        result = report[key]
        verdict = {True: "等价", False: "有差异", None: "无可比较行"}[result["equivalent"]]
        print(f"{label}：{verdict}（{result['difference_rows']} 行差异）")
        witness = result["witness"]
        if witness:
            print(f"  最小区分行 #{witness['index']} {json.dumps(witness['row'], ensure_ascii=False)}")
            for side, side_label in (("left", "左"), ("right", "右")):
                action = "保留" if witness[f"{side}_kept"] else "滤除"
                print(f"  {side_label}式 / {action}")
                for line in tree_lines(witness["traces"][side]):
                    print("    " + line)
    print("真值组合计数（左 → 右）")
    for a, counts in report["joint_counts"].items():
        for b, count in counts.items():
            if count:
                print(f"  {a} → {b}：{count}")
    if report["sqlite"]:
        print(f"SQLite {report['sqlite']['version']} 已核对 {report['sqlite']['checked_rows']} 行的表达式及实际 WHERE 选行")


def main(argv=None):
    parser = argparse.ArgumentParser(description="在显式有限域中检查两个可空 SQL 谓词")
    parser.add_argument("case", help="UTF-8 JSON 案例文件，- 表示标准输入")
    parser.add_argument("--sqlite", action="store_true", help="逐行用内存 SQLite 正常 SELECT 交叉核对")
    parser.add_argument("--json", action="store_true", help="输出完整机器可读报告")
    parser.add_argument("--max-rows", type=int, default=50000, help="域行数上限，默认 50000")
    parser.add_argument("--require", choices=["expression", "where", "both"],
                        help="流水线断言；指定的等价条件不成立时返回 1")
    args = parser.parse_args(argv)
    try:
        report = check(load_case(args.case), verify=args.sqlite, max_rows=args.max_rows)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            display(report)
    except (InputError, UnicodeError, OSError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2
    except (RuntimeError, sqlite3.Error) as exc:
        print(f"对照失败：{exc}", file=sys.stderr)
        return 3
    keys = ["where", "expression"] if args.require == "both" else [args.require]
    return int(any(key and not report[key]["equivalent"] for key in keys))


if __name__ == "__main__":
    sys.exit(main())
