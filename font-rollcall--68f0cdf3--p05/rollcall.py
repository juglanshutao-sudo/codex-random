#!/usr/bin/env python3
"""Audit OpenType face names and legacy style-link slots without installing fonts."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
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


def inspect_file(stream, path):
    with ExitStack() as stack:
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


def locale_name(platform, language):
    return f"{platform}:0x{language:04x}"


def audit(paths):
    faces, issues, files = [], [], {}
    paths, failures = collect(paths)
    for path in paths:
        try:
            with path.open("rb") as stream:
                checksum = hashlib.sha256()
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    checksum.update(block)
                digest = checksum.hexdigest()
                if digest in files:
                    files[digest]["paths"].append(str(path))
                    continue
                stream.seek(0)
                result = inspect_file(stream, path)
        except Exception as exc:
            # Third-party table decoders can raise different exceptions for malformed fonts.
            failures.append(dict(path=str(path), detail=f"{type(exc).__name__}: {exc}"))
            continue
        files[digest] = dict(sha256=digest, paths=[str(path)], faces=[f["id"] for f, _ in result])
        for face, problems in result:
            faces.append(face)
            issues.extend(problems)
    for group in files.values():
        if len(group["paths"]) > 1:
            paths_display = ", ".join(repr(p) for p in group["paths"])
            issues.append(finding("file.duplicate", group["faces"],
                                  f"整文件 SHA-256 相同，仅扫描一份：{paths_display}", "warning"))
    postscript = defaultdict(set)
    slots = defaultdict(set)
    for face in faces:
        for row in face["records"]:
            if row["id"] == 6 and row["value"]:
                postscript[row["value"]].add(face["id"])
            if row["id"] == 1 and row["value"].strip() and comparable(row):
                family = unicodedata.normalize("NFC", row["value"])
                slots[(row["platform"], row["language"], family, face["slot"])].add(face["id"])
    for ps, members in sorted(postscript.items()):
        if len(members) > 1:
            issues.append(finding("ps.collision", members, f"name ID 6 = {ps!r}"))
    overlaps = defaultdict(list)
    for (platform, language, family, slot), members in sorted(slots.items()):
        if len(members) > 1:
            overlaps[(family, slot, tuple(sorted(members)))].append(locale_name(platform, language))
    for (family, slot, members), locales in sorted(overlaps.items()):
        issues.append(finding("slot.overlap", members,
                              f"兼容家族 {family!r} / {slot}，记录平台与语言 {', '.join(locales)}"))
    return dict(schema=2, faces=faces, files=list(files.values()), findings=issues, input_errors=failures)


def comparable(row):
    # High language IDs reference per-font tags; their numeric values have no cross-font meaning.
    return row["platform"] in (0, 1, 3) and row["language"] < 0x8000


def locale_key(value):
    try:
        platform, language = (int(x, 0) for x in value.split(":"))
    except ValueError:
        raise argparse.ArgumentTypeError("格式示例 3:0x0804（平台:语言）") from None
    if platform not in (0, 1, 3) or not 0 <= language < 0x8000:
        raise argparse.ArgumentTypeError("请选择平台 0、1、3 及小于 0x8000 的标准语言编号")
    return platform, language


def locale_view(faces, key):
    platform, language = key
    groups = defaultdict(lambda: defaultdict(list))
    unresolved = []
    for face in faces:
        family_rows = [r for r in face["records"] if r["id"] == 1 and r["value"].strip()]
        exact = [r for r in family_rows if (r["platform"], r["language"]) == key]
        families = sorted({unicodedata.normalize("NFC", r["value"]) for r in exact})
        available = sorted({locale_name(r["platform"], r["language"]) for r in family_rows})
        if not families:
            reason = "该平台及语言没有可解码的 ID 1，需核对平台回退"
        elif len(families) > 1:
            reason = "同平台语言的多个 ID 1 相互矛盾，需核对原始编码记录"
        elif ((face["fs_selection"] & 1) != ((face["mac_style"] >> 1) & 1) or
              ((face["fs_selection"] >> 5) & 1) != (face["mac_style"] & 1) or
              (face["fs_selection"] & 64 and face["fs_selection"] & 33)):
            reason = "样式位矛盾，需在源工程确认四式槽"
        else:
            groups[families[0]][face["slot"]].append(face["id"])
            continue
        unresolved.append(dict(face=face["id"], reason=reason, families=families, available=available))
    return dict(locale=locale_name(platform, language),
                families=[dict(family=name, slots={slot: sorted(members[slot]) for slot in SLOTS if slot in members})
                          for name, members in sorted(groups.items())], unresolved=unresolved)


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
    for view in report.get("locale_views", []):
        lines.append(f"平台与语言 {view['locale']} · 按原始记录核对")
        for item in view["families"]:
            lines.append(f"  {item['family']!r}")
            for slot, members in item["slots"].items():
                lines.append(f"    {slot}  " + ", ".join(repr(m) for m in members))
        for item in view["unresolved"]:
            available = ", ".join(item["available"]) or "无"
            lines.append(f"  [?] {item['face']!r}  {item['reason']}；已有 ID 1 {available}")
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
    parser.add_argument("--locale", action="append", type=locale_key, default=[], metavar="PLATFORM:LANG",
                        help="展开该地区的家族与四式归属，可重复，如 3:0x0804")
    args = parser.parse_args(argv)
    try:
        report = audit(args.paths)
    except (OSError, ValueError, RuntimeError) as exc:
        report = dict(schema=2, faces=[], files=[], findings=[], input_errors=[dict(path="", detail=str(exc))])
    report["locale_views"] = [locale_view(report["faces"], key) for key in dict.fromkeys(args.locale)]
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else plain(report))
    if report["input_errors"]:
        return 2
    return int(any(x["severity"] == "error" or args.strict for x in report["findings"]))


if __name__ == "__main__":
    sys.exit(main())
