#!/usr/bin/env python3
"""Find the first new written attack in every part after each rehearsal mark."""
import argparse
import bisect
import csv
import io
import json
import os
import sys
import tempfile
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_XML = 64 * 1024 * 1024
FIELDS = ("section", "mark", "mark_bar", "mark_measure", "mark_q", "part_id",
          "part", "status", "entry_bar", "entry_measure", "entry_q", "silent_bars")
ZERO = Fraction(0)


def xml(data):
    try:
        root = ET.fromstring(data)
    except LookupError as err:
        raise ValueError(f"XML 声明的编码不可用：{err}") from err
    for node in root.iter():
        node.tag = node.tag.split("}", 1)[-1]
    return root


def read_score(path):
    if path.suffix.lower() == ".mxl" or zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as bundle:
            def member(name, limit):
                try:
                    info = bundle.getinfo(name)
                except KeyError as error:
                    raise ValueError(f"MXL 缺少 {name}") from error
                if info.file_size > limit:
                    raise ValueError(f"MXL 成员 {name} 超过读取上限")
                return bundle.read(info)
            manifest = xml(member("META-INF/container.xml", 1024 * 1024))
            roots = manifest.findall("rootfiles/rootfile")
            if not roots or not roots[0].get("full-path"):
                raise ValueError("MXL 未声明主乐谱路径")
            return xml(member(roots[0].get("full-path"), MAX_XML))
    if path.stat().st_size > MAX_XML:
        raise ValueError("MusicXML 超过 64 MiB 读取上限")
    return xml(path.read_bytes())


def amount(text, field, positive=False):
    try:
        value = Fraction(text or "")
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{field} 需要有效的数值，收到 {text!r}") from error
    if positive and value <= 0:
        raise ValueError(f"{field} 必须为正数")
    return value


@dataclass
class Bar:
    number: str
    extent: Fraction
    nominal: Fraction | None
    attacks: set
    sounding: bool
    marks: list


def read_part(node):
    bars = []
    divisions = meter = None
    for index, measure in enumerate(node.findall("measure")):
        number = measure.get("number")
        if number is None:
            raise ValueError(f"{node.get('id')} 序号 {index+1} 缺少小节编号")
        cursor = extent = ZERO
        attacks, marks = set(), []
        sounding = False
        prior_onset = None
        for item in measure:
            tag = item.tag
            if tag == "attributes" and item.find("divisions") is not None:
                divisions = amount(item.findtext("divisions"), "divisions", True)
            if tag == "attributes" and item.find("time") is not None:
                time = item.find("time")
                beats, units = time.findall("beats"), time.findall("beat-type")
                meter = None
                if beats and len(beats) == len(units):
                    meter = sum(4 * sum(amount(n,"beats",True) for n in (beat.text or "").split("+"))
                                / amount(unit.text,"beat-type",True) for beat,unit in zip(beats,units))
            if tag not in ("direction", "note", "backup", "forward"):
                continue
            if tag == "direction":
                for rehearsal in item.findall("direction-type/rehearsal"):
                    label = "".join(rehearsal.itertext()).strip()
                    if not label:
                        continue
                    offset = amount(item.findtext("offset", "0"), "offset")
                    if offset and divisions is None:
                        raise ValueError("排练号偏移前缺少 divisions")
                    marks.append((cursor + (offset / divisions if offset else 0), label))
                continue
            grace = tag == "note" and item.find("grace") is not None
            if grace:
                duration = ZERO
            else:
                if divisions is None:
                    raise ValueError(f"{node.get('id')} 小节 {number} 的时值前缺少 divisions")
                duration = amount(item.findtext("duration"), "duration", True) / divisions
            if tag in ("backup", "forward"):
                cursor += duration if tag == "forward" else -duration
                if cursor < 0:
                    raise ValueError(f"{node.get('id')} 小节 {number} 的 backup 越过小节起点")
                extent = max(extent, cursor)
                prior_onset = None
                continue
            chord = item.find("chord") is not None
            if chord and prior_onset is None:
                raise ValueError(f"{node.get('id')} 小节 {number} 的和弦没有起音")
            onset = prior_onset if chord else cursor
            if not chord:
                prior_onset = cursor
                cursor += duration
            extent = max(extent, onset + duration)
            played = item.find("pitch") is not None or item.find("unpitched") is not None
            if played and item.find("cue") is None:
                sounding = True
                if item.find("tie[@type='stop']") is None:
                    attacks.add(onset)
        bars.append(Bar(number, extent, meter if measure.get("implicit") != "yes" else None, attacks, sounding, marks))
    if not bars:
        raise ValueError(f"{node.get('id')} 没有小节")
    return bars


def analyze(root, selected=None, timing=False):
    if root.tag != "score-partwise":
        raise ValueError("需要 score-partwise 总谱")
    names = {}
    for item in root.findall("part-list/score-part"):
        key = item.get("id")
        if not key or key in names:
            raise ValueError("声部定义缺少 ID 或 ID 重复")
        names[key] = item.findtext("part-name") or key
    parts = {}
    for node in root.findall("part"):
        key = node.get("id")
        if key not in names or key in parts:
            raise ValueError(f"声部 ID 未定义或重复 {key!r}")
        parts[key] = read_part(node)
    if not parts or set(parts) != set(names):
        raise ValueError("声部清单与乐谱内容不一致")
    selected = selected or list(names)
    if any(p not in names for p in selected):
        raise ValueError("未知声部 ID；可用值为 " + ", ".join(names))
    first = next(iter(parts.values()))
    count = len(first)
    if any(len(bars) != count for bars in parts.values()):
        raise ValueError("总谱声部小节数量不同，无法按书写位置对齐")
    widths = []
    for column in zip(*parts.values()):
        written = max(b.extent for b in column)
        nominal = {b.nominal for b in column if b.nominal is not None}
        if not written and len(nominal) > 1:
            raise ValueError("空小节有多个拍号，无法确定全谱公共时长")
        width = written or next(iter(nominal), ZERO)
        if timing and not width:
            raise ValueError("空小节缺少可确定的时长，无法生成精确等待时值")
        widths.append(width)
    offsets = [ZERO]
    for width in widths:
        offsets.append(offsets[-1] + width)
    marks = defaultdict(list)
    for bars in parts.values():
        for i, bar in enumerate(bars):
            for offset, label in bar.marks:
                if not 0 <= offset <= widths[i]:
                    raise ValueError(f"排练号 {label!r} 超过小节 {bar.number} 范围")
                point = (i + 1, ZERO) if widths[i] and offset == widths[i] else (i, offset)
                if point[0] == count:
                    continue
                if label not in marks[point]:
                    marks[point].append(label)
    marks.setdefault((0, ZERO), ["起始"])
    starts = sorted(marks)
    end = (count, ZERO)
    lookup = {}
    for key in selected:
        bars = parts[key]
        onsets = sorted((i, q) for i, b in enumerate(bars) for q in b.attacks)
        silent = [0]
        for bar in bars:
            silent.append(silent[-1] + int(not bar.sounding))
        lookup[key] = onsets, silent
    rows = []
    for idx, start in enumerate(starts):
        limit = starts[idx + 1] if idx + 1 < len(starts) else end
        for key in selected:
            bars = parts[key]
            onsets, silent = lookup[key]
            pos = bisect.bisect_left(onsets, start)
            entry = onsets[pos] if pos < len(onsets) and onsets[pos] < limit else None
            last = entry or limit
            after_partial_start = start[0] + int(start[1] > 0)
            rests = max(0, silent[last[0]] - silent[after_partial_start])
            rows.append(dict(section=idx + 1, mark=" / ".join(marks[start]),
                mark_bar=start[0]+1, mark_measure=bars[start[0]].number, mark_q=str(start[1]),
                part_id=key, part=names[key], status="entry" if entry else "no_new_attack",
                entry_bar=entry[0]+1 if entry else None,
                entry_measure=bars[entry[0]].number if entry else None,
                entry_q=str(entry[1]) if entry else None, silent_bars=rests))
            if timing:
                rows[-1]["wait_q"] = (str(offsets[entry[0]] + entry[1] - offsets[start[0]] - start[1])
                                      if entry else None)
    return rows


def encode(rows, fmt):
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, (*FIELDS, "wait_q") if rows and "wait_q" in rows[0] else FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def save(path, data, source):
    if path.resolve() == source.resolve() or (path.exists() and path.samefile(source)):
        raise ValueError("输出路径与原谱相同")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
            dir=path.parent, delete=False) as out:
        name = Path(out.name)
    try:
        name.write_bytes(data.encode("utf-8"))
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="由排练记号生成各乐器首次新起音表，偏移单位为四分音符。")
    parser.add_argument("score", type=Path, help="partwise MusicXML 或压缩 MXL")
    parser.add_argument("--part", action="append", help="按声部 ID 筛选，可重复")
    parser.add_argument("--format", choices=("csv", "json"), default="csv")
    parser.add_argument("-o", "--output", type=Path, help="UTF-8 输出文件，默认标准输出")
    parser.add_argument("--timing", action="store_true", help="另加从排练号到首次起音的精确四分音符时长")
    args = parser.parse_args(argv)
    try:
        rows = analyze(read_score(args.score), list(dict.fromkeys(args.part)) if args.part else None, timing=args.timing)
        data = encode(rows, args.format)
        if args.output:
            save(args.output, data, args.score)
        else:
            sys.stdout.write(data)
        return 0
    except (OSError, ValueError, ET.ParseError, zipfile.BadZipFile, RuntimeError) as error:
        print(f"score-cues: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
