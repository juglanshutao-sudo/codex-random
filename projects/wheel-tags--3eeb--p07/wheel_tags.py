"""离线检查 wheel 文件名对目标 Python 环境的标签覆盖情况。"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

try:
    from packaging.requirements import Requirement
    from packaging.tags import Tag, sys_tags
    from packaging.utils import canonicalize_name, parse_wheel_filename
    from packaging.version import Version
except ImportError:
    raise SystemExit("需要 packaging，先执行 python -m pip install -r requirements.txt")

ATOM = re.compile(r"[A-Za-z0-9_]+-[A-Za-z0-9_]+-[A-Za-z0-9_]+", re.ASCII)


@dataclass(frozen=True)
class Wheel:
    filename: str
    name: str
    version: Version
    build: tuple
    tags: frozenset


def parse_inventory(names):
    projects = defaultdict(list)
    for filename in sorted(set(names)):
        if "/" in filename or "\\" in filename or not filename.isascii() or not filename.isprintable():
            raise ValueError(f"清单需要 wheel 文件名，不含目录或控制字符：{filename!r}")
        name, version, build, tags = parse_wheel_filename(filename)
        if any(not ATOM.fullmatch(str(tag)) for tag in tags):
            raise ValueError(f"非法 wheel 标签：{filename!r}")
        projects[name].append(Wheel(filename, name, version, build, tags))
    return projects


def read_inventory(args):
    if args.inventory is not None:
        lines = args.inventory.read_text(encoding="utf-8-sig").splitlines()
        return parse_inventory(line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#"))
    if not args.wheelhouse.is_dir():
        raise ValueError(f"wheelhouse 目录不存在：{args.wheelhouse}")
    return parse_inventory(p.name for p in args.wheelhouse.iterdir() if p.is_file() and p.suffix.lower() == ".whl")


def load_target(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip() or not data["name"].isprintable():
        raise ValueError(f"{path}：请提供非空单行 name")
    entries = data.get("tags")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path}：tags 应为非空的有序数组")
    prefs = {}
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, str) or not ATOM.fullmatch(entry):
            raise ValueError(f"{path}：第 {index} 项需为单个 interpreter-abi-platform 标签")
        tag = Tag(*entry.split("-"))
        if tag in prefs:
            raise ValueError(f"{path}：重复标签 {entry}")
        prefs[tag] = index
    return data["name"], prefs


def parse_requirement(text):
    req = Requirement(text)
    if req.extras or req.marker or req.url:
        raise ValueError(f"仅支持项目名和版本条件：{text!r}")
    return req


def check_cell(target, prefs, requirement, wheels, allow_pre):
    compatible = []
    records = []
    for wheel in wheels:
        record = {"filename": wheel.filename, "version": str(wheel.version)}
        records.append(record)
        spec = requirement.specifier
        if not spec.contains(wheel.version, prereleases=True):
            record["status"] = "version-excluded"
            continue
        if wheel.version.is_prerelease and not (allow_pre or spec.prereleases):
            record["status"] = "prerelease-excluded"
            continue
        best = min((tag for tag in wheel.tags if tag in prefs), key=prefs.get, default=None)
        if best is None:
            record.update(status="no-shared-tag", offered=sorted(map(str, wheel.tags)))
            continue
        rank = prefs[best]
        record.update(status="compatible", rank=rank, tag=str(best), build=list(wheel.build))
        # Catalog is filename-sorted. Equal version, tag rank and build retain that order.
        compatible.append(((wheel.version, -rank, wheel.build), record))
    selected = max(compatible, key=lambda entry: entry[0])[1] if compatible else None
    reason = None
    if selected is None:
        if not wheels:
            reason = "project-absent"
        elif any(r["status"] == "no-shared-tag" for r in records):
            reason = "no-shared-tag"
        else:
            reason = "no-eligible-version"
    return {"target": target, "requirement": str(requirement), "selected": selected,
            "reason": reason, "candidates": records}


REASONS = {"project-absent": "清单中没有该项目", "no-shared-tag": "轮包与目标没有共同标签",
           "no-eligible-version": "没有满足版本规则的轮包", "version-excluded": "不满足版本条件",
           "prerelease-excluded": "预发行版未启用", "compatible": "可匹配"}


def report(args):
    catalog = read_inventory(args)
    requirements = [parse_requirement(text) for text in args.require]
    targets = dict()
    for path in args.target:
        name, prefs = load_target(path)
        if name in targets:
            raise ValueError(f"重复的目标名称：{name!r}")
        targets[name] = prefs
    cells = [check_cell(name, prefs, req, catalog.get(canonicalize_name(req.name), []), args.pre)
             for name, prefs in targets.items() for req in requirements]
    return {"format_version": 1, "wheel_count": sum(map(len, catalog.values())),
            "targets": {name: len(prefs) for name, prefs in targets.items()},
            "cells": cells, "covered": sum(c["selected"] is not None for c in cells), "total": len(cells)}


def render(data, explain=False):
    lines = [f'覆盖 {data["covered"]}/{data["total"]}　·　清单 {data["wheel_count"]} 个 wheel']
    for cell in data["cells"]:
        label = f'{cell["target"]}  {cell["requirement"]}'
        selected = cell["selected"]
        if selected:
            lines.append(f'  ✓ {label}  →  {selected["filename"]}  [#{selected["rank"]} {selected["tag"]}]')
        else:
            lines.append(f'  × {label}  →  {REASONS[cell["reason"]]}')
        if explain:
            for candidate in cell["candidates"]:
                detail = REASONS[candidate["status"]]
                if candidate["status"] == "compatible":
                    detail += f' #{candidate["rank"]} {candidate["tag"]}'
                elif candidate["status"] == "no-shared-tag":
                    detail += "：" + ", ".join(candidate["offered"])
                lines.append(f'      {candidate["filename"]}  {detail}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    capture = cmds.add_parser("capture", help="在目标 Python 导出当前环境的完整标签 JSON")
    capture.add_argument("name", help="目标名称")
    check = cmds.add_parser("check", help="核对 wheel 清单与目标环境")
    source = check.add_mutually_exclusive_group(required=True)
    source.add_argument("--inventory", type=Path, help="每行一个 wheel 文件名的 UTF-8 文本")
    source.add_argument("--wheelhouse", type=Path, help="直接读取该目录中的 .whl 文件名")
    check.add_argument("--target", type=Path, action="append", required=True, help="可重复，按优先级排序的目标 JSON")
    check.add_argument("--require", action="append", required=True, help="可重复，例 'MarkupSafe>=3,<4'")
    check.add_argument("--pre", action="store_true", help="纳入预发行版本")
    check.add_argument("--format", choices=("text", "json"), default="text")
    check.add_argument("--explain", action="store_true", help="在终端逐轮包解释取舍")
    args = parser.parse_args()
    try:
        if args.cmd == "capture":
            if not args.name.strip() or not args.name.isprintable():
                raise ValueError("目标名称需要为非空可打印文本")
            print(json.dumps({"name": args.name, "tags": list(dict.fromkeys(map(str, sys_tags())))},
                             ensure_ascii=False, indent=2))
            return 0
        data = report(args)
        print(json.dumps(data, ensure_ascii=False, indent=2) if args.format == "json" else render(data, args.explain))
        return int(data["covered"] != data["total"])
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
