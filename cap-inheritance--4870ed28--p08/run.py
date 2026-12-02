#!/usr/bin/env python3
"""Compare the compiled effects of two self-contained terminfo sources."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


class InputError(ValueError):
    pass


@dataclass
class Snapshot:
    owners: dict
    parents: dict
    declarations: dict
    values: dict
    warnings: list


def invoke(args, root, warnings):
    db = str(root / "db")
    env = {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C",
           "HOME": str(root), "TERMINFO": db, "TERMINFO_DIRS": db}
    try:
        result = subprocess.run(args, cwd=root, env=env, capture_output=True,
                                encoding="utf-8", errors="backslashreplace", timeout=60)
    except FileNotFoundError:
        raise InputError(f"找不到命令 {args[0]}，请安装 ncurses 工具。") from None
    except subprocess.TimeoutExpired:
        raise InputError(f"{args[0]} 超过 60 秒。") from None
    diagnostics = result.stderr.strip().replace(str(root) + "/", "").splitlines()
    for message in diagnostics:
        if message not in warnings:
            warnings.append(message)
    # ncurses only reports an old-reader compatibility note for a one-word
    # description. Other diagnostics may mean it discarded source fields.
    severe = [message for message in diagnostics if not message.endswith(
        "older tic versions may treat the description field as an alias")]
    if result.returncode or severe:
        reason = "\n".join(diagnostics) or f"退出码 {result.returncode}"
        raise InputError(f"{args[0]} 诊断：{reason}")
    return result.stdout


def source_directory(text):
    """Read tic's one-field-per-line translation, before inheritance expansion."""
    owners = {}
    parents = {}
    declarations = {}
    primary = None
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line[0].isspace():
            field = line.strip().removesuffix(",")
            if field.startswith("use="):
                parents[primary].append(field[4:])
            elif field and not field.startswith("."):
                cap = re.split(r"[@=#]", field, maxsplit=1)[0]
                declarations[primary][cap] = field
            continue
        fields = line.removesuffix(",").split("|")
        primary = fields[0]
        for name in fields[:-1] or fields:
            if name in (".", "..") or not re.fullmatch(r"[a-zA-Z0-9_+.][a-zA-Z0-9_.+\-]*", name):
                raise InputError(f"不支持此终端名 {name!r}")
            if name in owners:
                raise InputError(f"重复名称或别名 {name}")
            owners[name] = primary
        parents[primary] = []
        declarations[primary] = {}
    if not owners:
        raise InputError("源文件没有终端条目")
    for child, uses in parents.items():
        for target in uses:
            if target not in owners:
                raise InputError(f"{child} 的 use={target} 未在本侧源文件定义")
    return owners, parents, declarations


def capabilities(text):
    values = {}
    for line in text.splitlines():
        if not line.startswith("\t"):
            continue
        field = line[1:].removesuffix(",")
        # The delimiter nearest the name is the type; the value may contain any of them.
        match = re.fullmatch(r"([^@=#]+)(?:([@=#])(.*))?", field)
        if not match:
            raise InputError(f"无法识别 infocmp 输出字段 {field!r}")
        name, delimiter, value = match.groups()
        if delimiter == "@":
            continue
        if delimiter == "#":
            values[name] = int(value, 0)
        elif delimiter == "=":
            values[name] = value
        else:
            values[name] = True
    return values


def snapshot(source, root):
    root.mkdir()
    db = root / "db"
    db.mkdir()
    (root / "input.ti").write_bytes(source.read_bytes())
    warnings = []
    listing = invoke(["tic", "-x", "-N", "-I", "-1", "-T", "-q", "input.ti"], root, warnings)
    owners, parents, declarations = source_directory(listing)
    invoke(["tic", "-x", "-o", str(db), "input.ti"], root, warnings)
    values = {}
    for primary in parents:
        text = invoke(["infocmp", "-x", "-1", "-T", "-A", str(db), primary], root, warnings)
        values[primary] = capabilities(text)
    return Snapshot(owners, parents, declarations, values, warnings)


def source_context(snapshot, names, caps):
    pending = [snapshot.owners[name] for name in names if name in snapshot.owners]
    result = {}
    while pending:
        entry = pending.pop()
        if entry in result:
            continue
        parents = snapshot.parents[entry]
        declared = snapshot.declarations[entry]
        uses = {alias: snapshot.owners[alias] for alias in parents}
        result[entry] = {"uses": parents, "resolved": uses,
                         "fields": {cap: declared[cap] for cap in sorted(caps)
                                    if cap in declared}}
        pending.extend(uses.values())
    return dict(sorted(result.items()))


def read_side(label, path, temp):
    try:
        return snapshot(path, Path(temp) / label)
    except (InputError, OSError) as err:
        raise InputError(f"{label} ({path}): {err}") from None


def compare(before, after, terms=(), caps=()):
    with tempfile.TemporaryDirectory(prefix="cap-inheritance-") as temp:
        old = read_side("before", before, temp)
        new = read_side("after", after, temp)
    names = sorted(set(terms) or old.owners.keys() | new.owners.keys())
    rows = []
    impact = {}
    for name in names:
        a, b = old.owners.get(name), new.owners.get(name)
        if a is None and b is None:
            raise InputError(f"两侧均无终端名 {name!r}")
        left, right = old.values.get(a, {}), new.values.get(b, {})
        changes, queried = {}, {}
        for cap in sorted(set(caps) or left.keys() | right.keys()):
            x, y = left.get(cap), right.get(cap)
            if caps:
                queried[cap] = [x, y]
            if type(x) is not type(y) or x != y:
                changes[cap] = [x, y]
                impact.setdefault(cap, []).append(name)
        if a is None:
            status = "added"
        elif b is None:
            status = "removed"
        elif a != b:
            status = "retargeted"
        elif changes:
            status = "changed"
        else:
            status = "unchanged"
        rows.append(dict(name=name, before=a, after=b, status=status,
                         changes=changes, queried=queried))
    context_caps = set(caps) or set(impact)
    return {"diagnostics": {"before": old.warnings, "after": new.warnings},
            "terminals": rows, "affected_by_capability": dict(sorted(impact.items())),
            "source_context": {"before": source_context(old, names, context_caps),
                               "after": source_context(new, names, context_caps)}}


LABELS = {"added": "新增", "removed": "移除", "retargeted": "更换主条目",
          "changed": "生效值改变", "unchanged": "生效值一致"}


def show_value(value):
    if value is None:
        return "缺失"
    if value is True:
        return "启用"
    return str(value) if isinstance(value, int) else f"「{value}」"


def render(report):
    lines = []
    rows = report["terminals"]
    affected = sum(row["status"] != "unchanged" for row in rows)
    lines.append(f"比较 {len(rows)} 个终端名，其中 {affected} 个受到影响（包含别名）。")
    for row in rows:
        label = LABELS[row["status"]]
        lines.append(f"\n{row['name']}  {label}  [{row['before'] or '无'} → {row['after'] or '无'}]")
        for cap, (old, new) in (row["queried"] or row["changes"]).items():
            lines.append(f"  {cap:<12} {show_value(old)} → {show_value(new)}")
    if report["affected_by_capability"]:
        lines.append("\n每项能力受影响的终端名")
        for cap, terms in report["affected_by_capability"].items():
            lines.append(f"  {cap:<12} {', '.join(terms)}")
    lines.append("\n源内声明与继承（每侧均从选定终端向上追溯）")
    for side, entries in report["source_context"].items():
        lines.append(side)
        for entry, record in entries.items():
            uses = [f"use={alias} ({record['resolved'][alias]})" for alias in record["uses"]]
            details = uses + list(record["fields"].values())
            lines.append(f"  {entry:<16} {'  '.join(details) or '—'}")
    for side, messages in report["diagnostics"].items():
        lines.extend(f"{side} 编译器提示：{message}" for message in messages)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="对比两份自包含 terminfo 源文件编译后的能力与继承。")
    parser.add_argument("before", type=Path, help="变更前的 terminfo 源")
    parser.add_argument("after", type=Path, help="变更后的 terminfo 源")
    parser.add_argument("--term", metavar="NAME", action="append", default=[],
                        help="终端名或别名，可重复。默认比较两侧并集。")
    parser.add_argument("--cap", metavar="CAP", action="append", default=[],
                        help="能力短名，可重复。仅比较选中能力，同时显示两侧值。")
    parser.add_argument("--json", action="store_true", help="输出结构化报告")
    args = parser.parse_args()
    try:
        report = compare(args.before, args.after, args.term, args.cap)
    except (InputError, OSError) as err:
        parser.exit(2, f"错误：{err}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render(report))


if __name__ == "__main__":
    main()
