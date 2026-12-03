#!/usr/bin/env python3
"""Prepare a numbered choice sheet and freeze confirmed choices into OBS UUID rules."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from rehome import Inventory, migrate, parse_config, read_document, write_copy


def rows_for(collection, roots, config):
    source, _ = read_document(collection)
    inventory = Inventory(roots)
    mappings, bindings = parse_config(config, inventory)
    entries = migrate(source, inventory, mappings, bindings)
    ids = Counter(s["uuid"] for s in source["sources"] if isinstance(s, dict) and isinstance(s.get("uuid"), str))
    rows = {}
    for row in entries:
        if row["status"] != "ambiguous":
            continue
        uid = row["uuid"]
        if not isinstance(uid, str) or not uid or ids[uid] != 1:
            raise ValueError(f"暂无法为缺少或重复 UUID 的源生成稳定规则: {row['name']}")
        rows[uid] = {"uuid": uid, "name": row["name"], "field": row["pointer"].rsplit("/", 1)[1],
                     "old": row["old"], "candidates": row["candidates"], "select": None}
    return rows


def freeze(sheet, current, config):
    if sheet.get("format") != 1 or not isinstance(sheet.get("choices"), list):
        raise ValueError("无法读取选择单格式")
    rules = {"mappings": [], "bindings": []}
    if config:
        base, _ = read_document(config)
        for key in rules:
            for rule in base.get(key, []):
                # A frozen file can be stored in a different directory.
                rules[key].append({**rule, "new": str((config.parent / rule["new"]).resolve())})
    seen = set()
    for saved in sheet["choices"]:
        if not isinstance(saved, dict) or not isinstance(saved.get("uuid"), str):
            raise ValueError("选择单含无效的源标识")
        uid = saved["uuid"]
        actual = current.get(uid)
        if uid in seen or actual is None or any(
                saved.get(k) != actual[k] for k in ("field", "old", "candidates")):
            raise ValueError(f"源属性或候选已变化，或选择单有重复项；请重新准备选择单: {uid}")
        seen.add(uid)
        choice = saved.get("select")
        if type(choice) is not int or not 1 <= choice <= len(actual["candidates"]):
            raise ValueError(f"请为 {actual['name']} 填写从 1 开始的候选序号")
        rules["bindings"].append({"uuid": uid, "field": actual["field"], "old": actual["old"],
                                  "new": actual["candidates"][choice - 1]})
    if set(current) != seen:
        raise ValueError("待确认源集合已变化，请重新准备选择单")
    return rules


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "freeze"):
        sub = subs.add_parser(action)
        sub.add_argument("collection", type=Path)
        sub.add_argument("--root", required=True, action="append", type=Path)
        sub.add_argument("--config", type=Path, help="复用已确认的基础规则；两步请使用同一规则")
        sub.add_argument("--sheet", required=True, type=Path, help="可编辑的 JSON 候选单，编号从 1 开始")
        if action == "freeze":
            sub.add_argument("--output", required=True, type=Path, help="新建可重复应用的 UUID 规则")
    args = parser.parse_args()
    try:
        rows = rows_for(args.collection, args.root, args.config)
        if args.action == "prepare":
            target = args.sheet
            result = {"format": 1, "choices": list(rows.values())}
        else:
            target = args.output
            sheet, _ = read_document(args.sheet)
            result = freeze(sheet, rows, args.config)
        write_copy(target, (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
        print(json.dumps({"action": args.action, "choices": len(rows), "written": str(target)}, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as err:
        print(f"候选单处理失败: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
