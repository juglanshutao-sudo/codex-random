#!/usr/bin/env python3
"""Audit OpenType face names and legacy style-link slots without installing fonts."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import unicodedata

from fontTools.ttLib import TTCollection, TTFont

NAME_IDS = (1, 2, 6, 16, 17)
SUFFIXES = {".ttf", ".otf", ".ttc", ".otc"}
SLOTS = ("Regular", "Italic", "Bold", "Bold Italic")


def priority(row):
    platform, encoding, language = row["platform"], row["encoding"], row["language"]
    if platform == 3 and language == 0x409:
        tier = 0
    elif platform == 1 and language == 0:
        tier = 1
    elif platform == 0:
        tier = 2
    else:
        tier = 3
    return tier, platform, language, encoding, row["value"]


def finding(code, faces, detail, severity="error"):
    return dict(code=code, faces=sorted(faces), detail=detail, severity=severity)


def inspect(font, face_id):
    problems = []
    records = []
    for record in font["name"].names:
        if record.nameID not in NAME_IDS:
            continue
        try:
            value = record.toUnicode()
        except (UnicodeError, LookupError) as exc:
            problems.append(finding("name.decode", [face_id], f"ID {record.nameID}: {exc}"))
            continue
        records.append(dict(id=record.nameID, platform=record.platformID, encoding=record.platEncID,
                            language=record.langID, value=value))
    records.sort(key=lambda row: (row["id"], priority(row)))
    names = {}
    for name_id in NAME_IDS:
        names[str(name_id)] = next((row["value"] for row in records
                                    if row["id"] == name_id and row["value"].strip()), None)
    for name_id in ("1", "2", "6"):
        if names[name_id] is None:
            problems.append(finding("name.missing", [face_id], f"缺少可用的 name ID {name_id}"))
    os2 = font["OS/2"]
    fs = os2.fsSelection
    mac = font["head"].macStyle
    italic, bold = bool(fs & 1), bool(fs & 32)
    slot = SLOTS[2 * bold + italic]
    if bool(mac & 1) != bold:
        problems.append(finding("style.bold", [face_id], "OS/2 bit 5 与 head bit 0 不一致"))
    if bool(mac & 2) != italic:
        problems.append(finding("style.italic", [face_id], "OS/2 bit 0 与 head bit 1 不一致"))
    if fs & 64 and (italic or bold):
        problems.append(finding("style.regular", [face_id], "OS/2 REGULAR 与 BOLD 或 ITALIC 同时设置"))
    ps_names = sorted({r["value"] for r in records if r["id"] == 6 and r["value"]})
    if len(ps_names) > 1:
        problems.append(finding("ps.variants", [face_id], "不同 name ID 6 记录使用不同名称", "warning"))
    for name in ps_names:
        if len(name) > 63 or any(not 33 <= ord(c) <= 126 or c in "[](){}<>/%" for c in name):
            problems.append(finding("ps.invalid", [face_id], f"ID 6 字符或长度超限 {name!r}"))
    return dict(id=face_id, names=names, records=records, os2_version=os2.version, fs_selection=fs,
                mac_style=mac, slot=slot, variable="fvar" in font), problems


def collect(paths):
    selected = {}
    failures = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            candidates = sorted(p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in SUFFIXES)
            if not candidates:
                failures.append(dict(path=str(path), detail="目录中没有 OpenType 字体"))
        else:
            candidates = [path]
        for candidate in candidates:
            selected.setdefault(candidate.resolve(), candidate)
    return sorted(selected.values(), key=str), failures


def inspect_file(path):
    with path.open("rb") as stream, ExitStack() as stack:
        magic = stream.read(4)
        stream.seek(0)
        if magic == b"ttcf":
            collection = TTCollection(stream, lazy=True)
            stack.callback(collection.close)
            fonts = collection.fonts
        elif magic in (b"OTTO", b"\x00\x01\x00\x00", b"true"):
            fonts = [stack.enter_context(TTFont(stream, lazy=True))]
        else:
            raise ValueError("需要 TTF、OTF 或 OpenType 集合")
        if not fonts:
            raise ValueError("集合中没有字面")
        return [inspect(font, f"{path}#{i}") for i, font in enumerate(fonts)]


def audit(paths):
    faces, issues = [], []
    paths, failures = collect(paths)
    for path in paths:
        try:
            result = inspect_file(path)
        except Exception as exc:
            # Third-party table decoders can raise different exceptions for malformed fonts.
            failures.append(dict(path=str(path), detail=f"{type(exc).__name__}: {exc}"))
            continue
        for face, problems in result:
            faces.append(face)
            issues.extend(problems)
    postscript = defaultdict(set)
    slots = defaultdict(set)
    for face in faces:
        for row in face["records"]:
            if row["id"] == 6 and row["value"]:
                postscript[row["value"]].add(face["id"])
        family = face["names"]["1"]
        if family:
            slots[(unicodedata.normalize("NFC", family), face["slot"])].add(face["id"])
    for ps, members in sorted(postscript.items()):
        if len(members) > 1:
            issues.append(finding("ps.collision", members, f"name ID 6 = {ps!r}"))
    for (family, slot), members in sorted(slots.items()):
        if len(members) > 1:
            issues.append(finding("slot.overlap", members, f"兼容家族 {family!r} / {slot}"))
    return dict(schema=1, faces=faces, findings=issues, input_errors=failures)


def plain(report):
    lines = []
    for face in report["faces"]:
        n = face["names"]
        lines.append(f"{face['id']!r}  {n['1']!r} / {n['2']!r}  → {face['slot']}")
        lines.append(f"  PS {n['6']!r}  排印家族 {(n['16'] or n['1'])!r} / {(n['17'] or n['2'])!r}"
                     f"  fsSelection=0x{face['fs_selection']:04x}  macStyle=0x{face['mac_style']:04x}")
    for issue in report["findings"]:
        lines.append(f"[{issue['severity']}] {issue['code']}  {issue['detail']}")
        lines.extend(f"  {face_id!r}" for face_id in issue["faces"])
    for error in report["input_errors"]:
        lines.append(f"[input] {error['path']!r}  {error['detail']!r}")
    lines.append(f"{len(report['faces'])} 个字面，{len(report['findings'])} 条发现，"
                 f"{len(report['input_errors'])} 个输入错误。")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="字体或递归扫描的目录")
    parser.add_argument("--json", action="store_true", help="向标准输出写入 JSON")
    parser.add_argument("--strict", action="store_true", help="警告也使检查失败")
    args = parser.parse_args(argv)
    try:
        report = audit(args.paths)
    except (OSError, ValueError, RuntimeError) as exc:
        report = dict(schema=1, faces=[], findings=[], input_errors=[dict(path="", detail=str(exc))])
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else plain(report))
    if report["input_errors"]:
        return 2
    return int(any(x["severity"] == "error" or args.strict for x in report["findings"]))


if __name__ == "__main__":
    sys.exit(main())
