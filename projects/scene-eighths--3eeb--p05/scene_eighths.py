#!/usr/bin/env python3
"""Lay out a Fountain draft and measure scene lengths for a scheduling breakdown."""
import argparse
import csv
import hashlib
import itertools
import json
import re
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

CAPACITY = 56
BODY = 60
HEADING = re.compile(r"^(?:INT\.?/EXT|I/E|INT|EXT|EST)(?:[. ]|$)", re.I)
NUMBER = re.compile(r"\s*#([\w.-]+)#\s*$")
PAGE_BREAK = re.compile(r"={3,}\Z")
PROFILE = "field-letter-56/v1"


class LayoutError(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    kind: str
    text: str
    source: int
    scene: str = ""
    right_source: int = 0


@dataclass
class Block:
    kind: str
    lines: list
    names: list = field(default_factory=list)
    peer: object = None


@dataclass
class Scene:
    key: str
    heading: str
    line: int
    blocks: list = field(default_factory=list)


def visible_lines(text):
    """Strip notes and boneyards while retaining original line numbers."""
    closer = None
    origin = 0
    for number, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        result = []
        i = 0
        while i < len(line):
            if closer:
                end = line.find(closer, i)
                if end == -1:
                    break
                i = end + len(closer)
                closer = None
            elif line[i:i+2] in ("[[", "/*"):
                closer = "]]" if line[i:i+2] == "[[" else "*/"
                origin = number
                i += 2
            else:
                result.append(line[i])
                i += 1
        yield number, "".join(result).strip()
    if closer:
        raise LayoutError(f"行 {origin} 的隐藏备注缺少 {closer}")


def character(name):
    return re.sub(r"(?:\s*\([^()]*\))+\s*$", "", name).strip()


def plain(value):
    # Matched inline emphasis only; escaped markup is held aside until the end.
    escaped = []
    def hold(match):
        escaped.append(match[1])
        return f"\x00{len(escaped)-1}\x00"
    value = re.sub(r"\\([*_\\])", hold, value)
    for mark in ("***", "**", "*", "_"):
        m = re.escape(mark)
        value = re.sub(m + r"(?=\S)(.+?)(?<=\S)" + m, r"\1", value)
    return re.sub(r"\x00(\d+)\x00", lambda t: escaped[int(t[1])], value)


def parse(text):
    if "\x00" in text:
        raise LayoutError("Fountain 文件含空字符；请转存 UTF-8 纯文本")
    lines = list(visible_lines(text))
    # A page break is a standalone element even with text on adjacent lines.
    groups = []
    for category, group in itertools.groupby(lines, lambda row: "break" if PAGE_BREAK.fullmatch(row[1])
                                            else "text" if row[1] else "blank"):
        if category == "text":
            groups.append(list(group))
        elif category == "break":
            groups.extend([entry] for entry in group)
    if groups and re.match(r"^(?:Title|Author|Authors|Credit|Source|Contact|Draft date|Copyright|Notes):",
                           groups[0][0][1], re.I):
        groups.pop(0)
    scenes = []
    ids = set()
    for group in groups:
        # Markers such as forced page breaks and headings may stand next to action.
        while group:
            n, first = group[0]
            if first.startswith(("#", "=")) and not PAGE_BREAK.fullmatch(first):
                group = group[1:]
                continue
            forced = first.startswith(".") and len(first) > 1 and first[1].isalnum()
            if forced or HEADING.match(first):
                heading = first[1:] if forced else first
                number = NUMBER.search(heading)
                key = number[1] if number else f"@{len(scenes)+1}"
                if key in ids:
                    raise LayoutError(f"行 {n} 重复场号 {key}；请给这场另一个场号")
                ids.add(key)
                heading = plain(heading[:number.start()] if number else heading).strip()
                if not heading:
                    raise LayoutError(f"行 {n} 场头为空")
                scenes.append(Scene(key, heading, n, [Block("heading", [(n, heading)])]))
                group = group[1:]
                continue
            if not scenes:
                if PAGE_BREAK.fullmatch(first):
                    group = group[1:]
                    continue
                scenes.append(Scene("@0", "序幕 / PREAMBLE", n))
            blocks = scenes[-1].blocks
            if PAGE_BREAK.fullmatch(first):
                blocks.append(Block("break", []))
                group = group[1:]
                continue
            name = first.removeprefix("@").removesuffix("^").strip()
            is_speaker = first.startswith("@") or (
                len(group) > 1 and first.isupper() and not first.startswith(("!", ">", "~")) and not first.endswith("TO:"))
            if is_speaker:
                if len(group) == 1 or not name:
                    raise LayoutError(f"行 {n} 角色提示缺少人名或对白")
                speech = Block("dialogue", [(n, plain(name))] + [(ln, plain(s)) for ln, s in group[1:]], [character(name)])
                if first.endswith("^"):
                    if not blocks or blocks[-1].kind != "dialogue":
                        raise LayoutError(f"行 {n} 双人对白前需要另一段单人对白")
                    left = blocks.pop()
                    blocks.append(Block("dual", left.lines, left.names + speech.names, speech))
                else:
                    blocks.append(speech)
            else:
                lines_out = []
                for ln, s in group:
                    if s.startswith(("!", "~")):
                        s = s[1:]
                    elif s.startswith(">"):
                        s = s[1:].removesuffix("<").strip()
                    lines_out.append((ln, plain(s)))
                blocks.append(Block("action", lines_out))
            break
    if not scenes:
        raise LayoutError("没有可排版的场景或正文；请添加场头或动作")
    return scenes


def cell_width(s):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def wrap(value, width):
    """Greedy word wrap, then split overlong words using display cells."""
    lines = []
    current = ""
    for word in value.split():
        if current and cell_width(current) + 1 + cell_width(word) <= width:
            current += " " + word
            continue
        if current:
            lines.append(current)
        current = ""
        used = 0
        for char in word:
            weight = cell_width(char)
            if used + weight > width:
                lines.append(current)
                current = ""
                used = 0
            current += char
            used += weight
    if current:
        lines.append(current)
    return lines or [""]


def dialogue_rows(lines, dual=False):
    result = []
    for index, (ln, value) in enumerate(lines):
        kind = "cue" if index == 0 else "parenthetical" if value.startswith(("(", "（")) else "speech"
        if dual:
            indent, width = {"cue": (2, 26), "parenthetical": (2, 24), "speech": (0, 28)}[kind]
        else:
            indent, width = {"cue": (22, 34), "parenthetical": (15, 26), "speech": (10, 35)}[kind]
        result.extend(Row(kind, " " * indent + part, ln) for part in wrap(value, width))
    return result


def render_block(block):
    if block.kind == "dialogue":
        return dialogue_rows(block.lines)
    if block.kind == "dual":
        left = dialogue_rows(block.lines, True)
        right = dialogue_rows(block.peer.lines, True)
        result = []
        for l, r in itertools.zip_longest(left, right):
            ltext = l.text if l else ""
            text = ltext + (" " * (32-cell_width(ltext)) + r.text if r else "")
            parts = [part for part in (l, r) if part]
            kind = ("speech" if any(part.kind == "speech" for part in parts)
                    else "parenthetical" if any(part.kind == "parenthetical" for part in parts) else "cue")
            result.append(Row(kind, text, l.source if l else 0, right_source=r.source if r else 0))
        return result
    return [Row(block.kind, part, ln) for ln, value in block.lines for part in wrap(value, BODY)]


def opening_height(block, rows):
    """Rows that must fit together at the start of this block."""
    if block.kind not in ("dialogue", "dual"):
        return 1
    spoken = next((j + 1 for j, row in enumerate(rows) if row.kind == "speech"), len(rows))
    return spoken + int(spoken < len(rows))  # a split needs room for (MORE)


def paginate(scenes):
    pages = [[]]
    def emit(row, owner):
        if len(pages[-1]) >= CAPACITY:
            pages.append([])
        pages[-1].append(replace(row, scene=owner))

    def new_page():
        if pages[-1]:
            pages.append([])

    for scene in scenes:
        for i, block in enumerate(scene.blocks):
            if block.kind == "break":
                new_page()
                continue
            rows = render_block(block)
            speech = block.kind in ("dialogue", "dual")
            keep = opening_height(block, rows)
            if block.kind == "heading":
                keep = len(rows)
                if i + 1 < len(scene.blocks) and scene.blocks[i+1].kind != "break":
                    following = scene.blocks[i+1]
                    keep += 1 + opening_height(following, render_block(following))
            if keep > CAPACITY:
                raise LayoutError(f"行 {block.lines[0][0]} 的场头或对白开头超过单页面容量；请缩短角色提示或拆分段落")
            if pages[-1] and CAPACITY - len(pages[-1]) < 1 + keep:
                new_page()
            if pages[-1]:
                emit(Row("gap", "", 0), "" if block.kind == "heading" else scene.key)
            if not speech:
                for row in rows:
                    emit(row, scene.key)
                continue
            start = 0
            while start < len(rows):
                room = CAPACITY - len(pages[-1])
                if len(rows)-start <= room:
                    for row in rows[start:]:
                        emit(row, scene.key)
                    break
                stop = start + room - 1
                # Preserve parentheticals with the following speech when feasible.
                while stop > start + 1 and rows[stop-1].kind == "parenthetical":
                    stop -= 1
                for row in rows[start:stop]:
                    emit(row, scene.key)
                emit(Row("more", " " * 22 + "(MORE)", rows[stop-1].source), scene.key)
                new_page()
                label = " / ".join(block.names) + " (CONT'D)"
                emit(Row("continued", " " * 10 + label, rows[stop].source), scene.key)
                start = stop
    return [p for p in pages if p]


def build(text):
    scenes = parse(text)
    pages = paginate(scenes)
    by_scene = {s.key: [] for s in scenes}
    unassigned = 0
    for page_n, page in enumerate(pages, 1):
        for owner, group in itertools.groupby(enumerate(page, 1), lambda pair: pair[1].scene):
            positions = [place for place, _ in group]
            if owner:
                by_scene[owner].append([page_n, positions[0], positions[-1]])
            else:
                unassigned += len(positions)
    strips = []
    for s in scenes:
        spans = by_scene[s.key]
        count = sum(b-a+1 for _, a, b in spans)
        eighths = (count + 6) // 7
        exact = Fraction(count, CAPACITY)
        nearest_64ths = round(exact * 64)
        strips.append(dict(scene=s.key, heading=s.heading, source_line=s.line, spans=spans, rows=count,
                           eighths=eighths, pages_exact=str(exact), nearest_64ths=nearest_64ths,
                           quantization_error_pages=str(Fraction(nearest_64ths, 64) - exact),
                           rounding_over_pages=str(Fraction(eighths, 8) - exact),
                           cast=list(dict.fromkeys(n for block in s.blocks for n in block.names))))
    total_rows = sum(s["rows"] for s in strips)
    total_eighths = sum(s["eighths"] for s in strips)
    report = dict(profile=PROFILE, rows_per_page=CAPACITY, physical_pages=len(pages),
                  unassigned_printed_rows=unassigned,
                  unused_page_rows=len(pages)*CAPACITY-unassigned-total_rows,
                  scene_rows=total_rows, whole_script_eighths=(total_rows+6)//7, sum_scene_eighths=total_eighths,
                  rounding_over_pages=str(Fraction(total_eighths,8)-Fraction(total_rows,CAPACITY)), scenes=strips)
    return report, pages


def source_label(row):
    left = str(row.source or "-")
    return f"{left}/{row.right_source}" if row.right_source else left


def page_text(pages):
    return "".join(f"\nPAGE {p} / {PROFILE}\n" + "".join(
        f"{p:02}:{n:02}  {r.scene or '-':>5}  {source_label(r):>7} | {r.text}\n"
        for n, r in enumerate(page, 1)) for p, page in enumerate(pages, 1))


def export(folder, report, pages):
    if folder.exists() or folder.is_symlink():
        raise LayoutError(f"导出目录已存在 {folder}；请另选新目录")
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".eighths-") as temp:
        bundle = Path(temp) / "bundle"
        bundle.mkdir()
        (bundle / "pages.txt").write_text(page_text(pages), encoding="utf-8")
        (bundle / "breakdown.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (bundle / "strips.csv").open("w", newline="", encoding="utf-8") as f:
            fields = ("scene", "heading", "source_line", "spans", "rows", "eighths", "pages_exact", "rounding_over_pages", "nearest_64ths", "quantization_error_pages", "cast")
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for scene in report["scenes"]:
                w.writerow(dict(scene, spans="; ".join(f"{p}:{a}-{b}" for p,a,b in scene["spans"]), cast=" | ".join(scene["cast"])))
        bundle.rename(folder)


def main(argv=None):
    parser = argparse.ArgumentParser(description="按固定排版档测量 Fountain 剧本每场篇幅并生成制片工单。")
    parser.add_argument("script", type=Path, help="UTF-8 .fountain 草稿")
    parser.add_argument("--out", type=Path, metavar="NEW_DIR", help="保存工单、逐页稿和计算明细到新的目录；省略时预览")
    args = parser.parse_args(argv)
    try:
        source = args.script.read_bytes()
        report, pages = build(source.decode("utf-8-sig"))
        report["source_sha256"] = hashlib.sha256(source).hexdigest()
        if args.out:
            export(args.out, report, pages)
        for s in report["scenes"]:
            print(f"{s['scene']:>5}  {s['eighths']:>3}/8  {s['heading']}")
        print(f"{len(report['scenes'])} 场 · {len(pages)} 个排版页 · 逐场合计 {report['sum_scene_eighths']}/8 · 取整多计 {report['rounding_over_pages']} 页")
        if args.out:
            print(args.out)
        return 0
    except (OSError, UnicodeError, LayoutError) as exc:
        print(f"无法生成工单：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
