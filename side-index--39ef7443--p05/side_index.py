#!/usr/bin/env python3
"""Reconstruct cassette-side index positions using retained, side-local elapsed time."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from pathlib import Path


class InputError(ValueError):
    """An input cannot be interpreted under the declared timeline model."""


CLOCK = re.compile(r"(?:(\d{1,8}):([0-5][0-9])|([0-9]{1,8})):([0-5][0-9])(?:\.([0-9]{1,3}))?", re.ASCII)
INDEX_FIELDS = ("id", "local", "side", "title", "synopsis", "source")
ACCESS_FIELDS = ("id", "title", "synopsis", "index_source", "local", "side", "side_source", "access", "access_id")


def millis(value):
    match = CLOCK.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise InputError(f"无效时码 {value!r}，请用 M:SS 或 H:MM:SS，可带 1–3 位小数")
    hours, minutes, short_minutes, seconds, fraction = match.groups()
    return ((int(hours or 0) * 60 + int(minutes or short_minutes)) * 60 + int(seconds)) * 1000 + int((fraction or "").ljust(3, "0"))


def clock(value):
    seconds, fraction = divmod(value, 1000)
    minutes, sec = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02d}:{minute:02d}:{sec:02d}" + (f".{fraction:03d}" if fraction else "")


@dataclass(frozen=True)
class Side:
    id: str
    duration: int
    start: int
    source: str


@dataclass(frozen=True)
class Entry:
    id: str
    local: int
    anchor: str
    title: str
    synopsis: str
    source: str


def field(data, name, context):
    value = data.get(name)
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise InputError(f"{context} 的 {name} 需为非空文本，首尾不能有空白")
    return value


def read_utf8(path):
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig"), hashlib.sha256(raw).hexdigest()
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: 需要 UTF-8 文本") from exc


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"JSON 键重复：{key!r}")
        result[key] = value
    return result


def read_inputs(manifest, index):
    content, manifest_hash = read_utf8(manifest)
    spec = json.loads(content, object_pairs_hook=unique_object)
    if not isinstance(spec, dict) or spec.get("clock") != "retained-side-elapsed" or spec.get("assembly") != "ordered-concatenation":
        raise InputError("清单须声明 clock=retained-side-elapsed 与 assembly=ordered-concatenation")
    access = field(spec, "access_id", "清单")
    if not isinstance(spec.get("sides"), list) or not spec["sides"]:
        raise InputError("sides 必须包含至少一个磁带面")
    sides, identifiers, start = [], set(), 0
    for i, raw in enumerate(spec["sides"], 1):
        context = f"清单第 {i} 面"
        if not isinstance(raw, dict):
            raise InputError(f"{context} 需要对象")
        identifier = field(raw, "id", context)
        if identifier in identifiers:
            raise InputError(f"{context} 面号重复：{identifier}")
        duration = millis(field(raw, "duration", context))
        if duration <= 0:
            raise InputError(f"{context} 保留时长必须大于零")
        sides.append(Side(identifier, duration, start, field(raw, "source", context)))
        identifiers.add(identifier)
        start += duration

    content, index_hash = read_utf8(index)
    reader = csv.DictReader(io.StringIO(content, newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(INDEX_FIELDS):
        raise InputError("CSV 表头必须各出现一次：" + ",".join(INDEX_FIELDS))
    entries, seen = [], set()
    for row in reader:
        context = f"CSV 至第 {reader.line_num} 行"
        if None in row or any(value is None for value in row.values()):
            raise InputError(f"{context} 列数与表头不一致")
        identifier, anchor = field(row, "id", context), row["side"]
        if identifier in seen:
            raise InputError(f"{context} 条目 ID 重复：{identifier}")
        if anchor and anchor not in identifiers:
            raise InputError(f"{context} 未知面号：{anchor!r}")
        try:
            local = millis(row["local"])
        except InputError as exc:
            raise InputError(f"{context} {identifier}: {exc}") from exc
        entries.append(Entry(identifier, local, anchor, field(row, "title", context),
                             row["synopsis"], field(row, "source", context)))
        seen.add(identifier)
    if not entries:
        raise InputError("索引至少需要一条记录")
    return access, sides, entries, {"manifest_sha256": manifest_hash, "index_sha256": index_hash}


def allowed(entry, side):
    return entry.local < side.duration and (not entry.anchor or entry.anchor == side.id)


def solve(sides, entries):
    """Each transition is monotone; an extreme reachable side decides reachability."""
    forward = []
    for i, row in enumerate(entries):
        lower = 0 if i == 0 else forward[-1][0] + (row.local < entries[i - 1].local)
        reachable = [s for s in range(lower, len(sides)) if allowed(row, sides[s])]
        if not reachable:
            previous = forward[-1] if i else []
            reasons = []
            for s, side in enumerate(sides):
                why = []
                if row.anchor and row.anchor != side.id:
                    why.append("different_anchor")
                if row.local >= side.duration:
                    why.append("outside_retained_side")
                if s < lower:
                    why.append("side_order_or_clock_reset")
                reasons.append({"side": side.id, "reasons": why})
            return [], {"entry": row.id, "source": row.source, "local": clock(row.local),
                        "anchor": row.anchor or None,
                        "previous_entry": entries[i - 1].id if i else None,
                        "previous_reachable_sides": [sides[s].id for s in previous],
                        "side_checks": reasons}
        forward.append(reachable)
    viable = [None] * len(entries)
    viable[-1] = forward[-1]
    for i in range(len(entries) - 2, -1, -1):
        upper = viable[i + 1][-1] - (entries[i + 1].local < entries[i].local)
        viable[i] = forward[i][:bisect_right(forward[i], upper)]
    return viable, None


def witness(entries, viable, index, side):
    if side not in viable[index]:
        raise InputError(f"{entries[index].id} 的指定面不参与任何完整轨迹")
    path = [side] * len(entries)
    for i in range(index - 1, -1, -1):
        maximum = path[i + 1] - (entries[i + 1].local < entries[i].local)
        path[i] = viable[i][bisect_right(viable[i], maximum) - 1]
    for i in range(index + 1, len(entries)):
        minimum = path[i - 1] + (entries[i].local < entries[i - 1].local)
        path[i] = viable[i][bisect_left(viable[i], minimum)]
    return path


def access_row(access, row, side):
    return dict(id=row.id, title=row.title, synopsis=row.synopsis,
                index_source=row.source, local=clock(row.local), side=side.id,
                side_source=side.source, access=clock(side.start + row.local), access_id=access)


def csv_rows(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=ACCESS_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def report(access, sides, entries, stamps, viable, conflict):
    resolved, details = [], []
    if not conflict:
        for i, row in enumerate(entries):
            candidates = [access_row(access, row, sides[s]) for s in viable[i]]
            if len(candidates) == 1:
                resolved.append(candidates[0])
            details.append({"id": row.id, "local": clock(row.local), "anchor": row.anchor or None,
                            "title": row.title, "synopsis": row.synopsis, "source": row.source,
                            "status": "resolved" if len(candidates) == 1 else "ambiguous",
                            "candidates": [{"side": c["side"], "access": c["access"]} for c in candidates]})
    return resolved, {
        "schema": "side-index.review/1", "access_id": access, "inputs": stamps,
        "status": "contradiction" if conflict else ("resolved" if len(resolved) == len(entries) else "review"),
        "sides": [{"id": s.id, "duration": clock(s.duration), "start": clock(s.start), "source": s.source} for s in sides],
        "input_entries": len(entries), "resolved": len(resolved),
        "ambiguous": None if conflict else len(entries) - len(resolved),
        "conflict": conflict, "entries": details}


def export(folder, rows, data):
    if folder.exists():
        raise InputError(f"输出目录已存在，请指定一个新目录：{folder}")
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".side-index-") as stage:
        ready = Path(stage) / "report"
        ready.mkdir()
        with (ready / "resolved.csv").open("w", encoding="utf-8", newline="") as stream:
            csv_rows(stream, rows)
        (ready / "review.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ready.rename(folder)


def parser():
    main = argparse.ArgumentParser(description="Side Index · 将磁带面内索引映射到连续访问录音")
    sub = main.add_subparsers(dest="command", required=True)
    for command, description in [("check", "检查并列出所有完整轨迹允许的时码"), ("witness", "打印一个指定候选所在的完整轨迹 CSV")]:
        action = sub.add_parser(command, help=description, description=description)
        action.add_argument("manifest", type=Path, help="按拼接顺序列出的磁带面 JSON")
        action.add_argument("index", type=Path, help="原始条目顺序的 UTF-8 CSV")
        if command == "check":
            action.add_argument("--out", type=Path, help="创建新目录并保存 resolved.csv / review.json")
        else:
            action.add_argument("entry", help="条目 ID")
            action.add_argument("side", help="待验证面号")
    return main


def run(argv=None):
    args = parser().parse_args(argv)
    try:
        access, sides, entries, stamps = read_inputs(args.manifest, args.index)
        viable, conflict = solve(sides, entries)
        if args.command == "witness":
            if conflict:
                print(f"矛盾 | 第一处前缀断在 {conflict['entry']}（{conflict['source']}）", file=sys.stderr)
                return 1
            indexes = {row.id: i for i, row in enumerate(entries)}
            labels = {side.id: s for s, side in enumerate(sides)}
            if args.entry not in indexes or args.side not in labels:
                raise InputError("未找到指定的条目 ID 或面号")
            path = witness(entries, viable, indexes[args.entry], labels[args.side])
            csv_rows(sys.stdout, (access_row(access, row, sides[s]) for row, s in zip(entries, path)))
            return 0
        resolved, data = report(access, sides, entries, stamps, viable, conflict)
        if args.out:
            export(args.out, resolved, data)
        if conflict:
            print(f"矛盾 | 第一处前缀断在 {conflict['entry']}（{conflict['source']}）")
            print(f"上一行 {conflict['previous_entry']} 可达面：{', '.join(conflict['previous_reachable_sides']) or '—'}")
            print("本行各面：" + " | ".join(x["side"] + " " + ", ".join(x["reasons"]) for x in conflict["side_checks"]))
            return 1
        print(f"{access} | {len(entries)} 条 · {len(resolved)} 已定位 · {data['ambiguous']} 待核")
        for row in data["entries"]:
            label = "定" if row["status"] == "resolved" else "待核"
            options = " / ".join(f"{c['side']} {c['access']}" for c in row["candidates"])
            print(f"[{label}] {row['id']}  {row['title']}  {options}")
        return 0
    except (InputError, OSError, csv.Error, json.JSONDecodeError) as exc:
        print("输入或输出错误：" + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(run())
