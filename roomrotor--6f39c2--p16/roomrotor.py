#!/usr/bin/env python3
"""RoomRotor — solve, audit, and verify stable-roommates profiles."""
import argparse
import json
from pathlib import Path
import sys

from census import census, check_census
from problem import InputError, audit, validate_profile
from solver import solve
from verifier import verify


def unique_keys(items):
    result = {}
    for k, v in items:
        if k in result:
            raise InputError(f"重复的 JSON 键 {k!r}")
        result[k] = v
    return result


def read(path):
    raw = sys.stdin.buffer.read().decode("utf-8") if path == "-" else Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(raw, object_pairs_hook=unique_keys)
    except json.JSONDecodeError as exc:
        raise InputError(f"{path} 第 {exc.lineno} 行第 {exc.colno} 列 JSON 错误") from exc


def main():
    # argparse can emit help or diagnostics before command dispatch.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="求稳定搭档配对、查阻塞对、复核消除证书")
    cmds = parser.add_subparsers(dest="action", required=True)
    for name, doc, extra in [
        ("solve", "生成配对或无解证书", None),
        ("audit", "列出候选配对的全部阻塞对", "pairs"),
        ("verify", "逐步核对配对或无解证书", "certificate"),
        ("census", "为至多十人生成每个完美配对的稳定性清单", None),
        ("verify-census", "用原始名次与分组计数核对逐项清单", "certificate"),
    ]:
        command = cmds.add_parser(name, help=doc)
        command.add_argument("profile", help="偏好表 JSON 路径，- 表示标准输入")
        if extra:
            command.add_argument(extra, help="JSON 路径，- 表示标准输入")
    args = parser.parse_args()
    try:
        extra = getattr(args, "pairs", getattr(args, "certificate", None))
        if args.profile == extra == "-":
            raise InputError("两个文件不能同时使用标准输入")
        prefs = validate_profile(read(args.profile))
        if args.action == "solve":
            report = solve(prefs)
        elif args.action == "audit":
            report = audit(prefs, read(args.pairs))
        elif args.action == "census":
            report = census(prefs)
        elif args.action == "verify-census":
            report = check_census(prefs, read(args.certificate))
        else:
            report = verify(prefs, read(args.certificate))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"RoomRotor 错误：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
