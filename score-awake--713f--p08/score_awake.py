#!/usr/bin/env python3
"""Compile whole-measure MusicXML navigation to a two-way rehearsal roadbook."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path, PurePosixPath

LIMIT = 32 * 1024 * 1024
MARKS = {"segno", "coda", "dalsegno", "dacapo", "tocoda", "fine", "forward-repeat"}
JUMPS = {"dacapo", "dalsegno", "fine", "tocoda"}


class ScoreError(ValueError):
    def __init__(self, code, message, **where):
        self.detail = {"error": code, "message": message, **where}
        super().__init__(message)


def fail(code, message, **where):
    raise ScoreError(code, message, **where)


def xml(data):
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        fail("invalid-xml", str(exc))
    for el in root.iter():
        el.tag = el.tag.split("}")[-1]
    return root


def read_score(path):
    if path.stat().st_size > LIMIT:
        fail("size-limit", "文件超过 32 MiB。")
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            def member(name):
                if len([e for e in z.infolist() if e.filename == name]) != 1:
                    fail("package-member", f"MXL 条目缺失或重名 {name!r}")
                if z.getinfo(name).file_size > LIMIT:
                    fail("size-limit", f"MXL 条目超过 32 MiB {name!r}")
                return z.read(name)
            manifest = xml(member("META-INF/container.xml"))
            entries = manifest.findall("rootfiles/rootfile")
            if not entries:
                fail("package-root", "MXL 清单没有主乐谱。")
            name = entries[0].get("full-path", "")
            if not name or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
                fail("package-root", "MXL 主乐谱路径无效。")
            return xml(member(name))
    return xml(path.read_bytes())


def values(number, where):
    if not re.fullmatch(r'\s*[1-9]\d*(\s*,\s*[1-9]\d*)*\s*', number or ""):
        fail("ending-number", "房号须为用逗号隔开的正整数。", **where)
    nums = tuple(sorted(set(int(x) for x in number.split(","))))
    if nums[-1] > 10000:
        fail("repeat-limit", "单段最多 10000 遍。", **where)
    return nums


@dataclass
class Measure:
    loc: dict
    marks: dict = field(default_factory=dict)
    visual: list = field(default_factory=list)
    origins: dict = field(default_factory=dict)

    def add(self, key, value):
        if key in self.marks and self.marks[key] != value:
            fail("conflicting-signs", f"同一小节的 {key} 指令冲突。", **self.loc)
        self.marks[key] = value
        self.origins[key] = self.loc


def text_kind(words):
    # A words element also carries playing instructions. Only complete,
    # conventional navigational phrases deserve a missing-playback diagnostic.
    t = " ".join(words.casefold().strip().rstrip(".,:;!").split())
    signs = [(r"(?:d\s*\.?\s*s\.?|dal segno)(?:\s+al(?:la)?\s+(?:coda|fine))?", "dalsegno"),
             (r"(?:d\s*\.?\s*c\.?|da capo)(?:\s+al(?:la)?\s+(?:coda|fine))?", "dacapo"),
             (r"(?:to|al|alla) coda", "tocoda"), (r"fine", "fine"),
             (r"segno", "segno"), (r"coda", "coda")]
    for pattern, key in signs:
        if re.fullmatch(pattern, t):
            return key


def read_measure(el, loc):
    bar = Measure(loc)
    cursor = extent = Fraction(0)
    positioned = []
    for child in el:
        if child.tag in ("note", "backup", "forward"):
            if child.tag == "note" and (child.find("chord") is not None or child.find("grace") is not None):
                continue
            try:
                duration = Fraction(child.findtext("duration", "0"))
            except (ValueError, ZeroDivisionError):
                fail("duration", "无法确定小节内位置。", **loc)
            cursor += -duration if child.tag == "backup" else duration
            extent = max(extent, cursor)
        elif child.tag == "barline":
            side = child.get("location", "right")
            for symbol in child:
                if symbol.tag in ("segno", "coda"):
                    bar.visual.append((symbol.tag, symbol.tag, loc))
                if symbol.tag == "repeat":
                    way = symbol.get("direction")
                    if (way, side) == ("forward", "left"):
                        bar.add("start", True)
                    elif (way, side) == ("backward", "right"):
                        count = symbol.get("times")
                        if count is not None and (not count.isdigit() or not 1 <= int(count) <= 10000):
                            fail("repeat-count", "反复次数须在 1 到 10000 之间。", **loc)
                        after = symbol.get("after-jump", "no")
                        if after not in ("yes", "no"):
                            fail("after-jump", "after-jump 须为 yes 或 no。", **loc)
                        bar.add("back", (int(count) if count else None, after))
                    else:
                        fail("bar-location", "仅支持左界正反复和右界倒反复。", **loc)
                if symbol.tag == "ending":
                    typ = symbol.get("type")
                    if typ == "start" and side == "left":
                        key = "ending-start"
                    elif typ in ("stop", "discontinue") and side == "right":
                        key = "ending-end"
                    else:
                        fail("ending-boundary", "房号须从小节左界开始，到右界结束。", **loc)
                    bar.add(key, values(symbol.get("number"), loc))
        elif child.tag in ("sound", "direction"):
            if child.tag == "direction":
                for item in child.findall("direction-type/*"):
                    if item.tag in ("segno", "coda"):
                        bar.visual.append((item.tag, item.tag, loc))
                    elif item.tag == "words" and item.text:
                        key = text_kind(item.text)
                        if key:
                            bar.visual.append((key, item.text, loc))
                            if key in ("dalsegno", "dacapo"):
                                suffix = re.search(r"al(?:la)?\s+(coda|fine)[\s.,:;!]*$", item.text.casefold())
                                if suffix:
                                    bar.add("continue-to", "tocoda" if suffix[1] == "coda" else "fine")
            sounds = [child] if child.tag == "sound" else child.findall("sound")
            for sound in sounds:
                for key in MARKS.intersection(sound.attrib):
                    val = sound.get(key).strip()
                    if not val or key in ("dacapo", "forward-repeat") and val != "yes":
                        fail("sound-value", f"{key} 属性值无效。", **loc)
                    if sound.get("time-only"):
                        fail("time-only", "此条件指定了逐次回放规则，需人工复核。", **loc)
                    try:
                        offset = Fraction(sound.findtext("offset", child.findtext("offset", "0")))
                    except (ValueError, ZeroDivisionError):
                        fail("offset", "回放偏移量无效。", **loc)
                    positioned.append((key, cursor + offset))
                    bar.add("start" if key == "forward-repeat" else key, True if key == "forward-repeat" else val)
    for key, pos in positioned:
        if pos not in (0, extent) or key in ("segno", "coda", "forward-repeat") and pos != 0:
            fail("partial-measure", f"{key} 的位置无法表达为整小节入口或出口。", **loc)
    return bar


def merge_score(root):
    if root.tag != "score-partwise":
        fail("score-format", "输入须为 score-partwise MusicXML。")
    parts = root.findall("part")
    if not parts:
        fail("empty-score", "乐谱缺少声部。")
    bars = []
    ids = set()
    for part_index, part in enumerate(parts):
        pid = part.get("id", "")
        if not pid or pid in ids:
            fail("part-id", "声部 ID 缺失或重名。", part=pid)
        ids.add(pid)
        measures = part.findall("measure")
        if part_index and len(measures) != len(bars):
            fail("part-alignment", "声部小节数不一致。", part=pid)
        for i, el in enumerate(measures):
            loc = {"part":pid, "source":i+1, "label":el.get("number", "")}
            b = read_measure(el, loc)
            if not part_index:
                bars.append(b)
            else:
                target = bars[i]
                if loc["label"] != target.loc["label"]:
                    fail("part-alignment", "同一谱序的声部小节标签不同。", **loc)
                for key, value in b.marks.items():
                    if key in target.marks and target.marks[key] != value:
                        fail("part-conflict", f"声部对 {key} 的指定不同。", **loc)
                    target.marks[key] = value
                    target.origins.setdefault(key, loc)
                target.visual.extend(b.visual)
    if not bars:
        fail("empty-score", "声部没有小节。")
    for b in bars:
        for key, description, loc in b.visual:
            if key not in b.marks:
                fail("visual-only", f"图文 {description!r} 缺少对应的 sound/{key} 回放标记。", **loc)
        if len(JUMPS.intersection(b.marks)) > 1:
            fail("competing-exits", "同一小节有多个跳转出口。", **b.loc)
    return bars


@dataclass
class Section:
    start: int
    back: int
    end: int
    times: int
    after: str
    choices: list = field(default_factory=list)


def structure(bars):
    opens, spans, sections = [], {}, []
    bracket = None
    for i, b in enumerate(bars):
        m = b.marks
        if "start" in m:
            opens.append(i)
        if "ending-start" in m:
            if bracket is not None:
                fail("ending-overlap", "房号线重叠。", **b.loc)
            bracket = (i, m["ending-start"])
        if "ending-end" in m:
            if bracket is None or m["ending-end"] != bracket[1]:
                fail("ending-mismatch", "房号终点与起点不符。", **b.loc)
            spans[bracket[0]] = (i, bracket[1])
            bracket = None
        if "back" in m:
            start = opens.pop() if opens else 0
            if any(s.start == start for s in sections):
                fail("repeat-pair", "无法唯一确定倒反复所指的起点。", **b.loc)
            count, after = m["back"]
            sections.append(Section(start, i, i, count or 2, after))
    if opens or bracket is not None:
        i = opens[-1] if opens else bracket[0]
        fail("unclosed", "反复或房号线没有终点。", **bars[i].loc)
    by_end = {last: first for first, (last, _) in spans.items()}
    for s in sections:
        if s.back not in by_end:
            continue
        first = by_end[s.back]
        if first < s.start or first not in spans:
            fail("ending-owner", "房号不能归入唯一反复段。", **bars[s.back].loc)
        next_start = first
        assigned = set()
        while next_start in spans:
            last, nums = spans.pop(next_start)
            if assigned.intersection(nums):
                fail("ending-overlap", "各房的适用遍次重复。", **bars[next_start].loc)
            assigned.update(nums)
            s.choices.append((next_start, last, nums))
            s.end = last
            next_start = last + 1
        if assigned != set(range(1, max(assigned)+1)) or len(s.choices) < 2:
            fail("ending-coverage", "房号必须连续覆盖每遍并包含尾房。", **bars[first].loc)
        s.times = max(assigned)
        if bars[s.back].marks["back"][0] not in (None, s.times):
            fail("ending-count", "房号与反复次数互相矛盾。", **bars[s.back].loc)
    if spans:
        fail("ending-owner", "房号缺少相应的倒反复。", **bars[next(iter(spans))].loc)
    for s in sections:
        for t in sections:
            if s.start < t.start <= s.end and t.end > s.end:
                fail("crossing-repeats", "反复段交叉。", **bars[t.start].loc)
            if s.choices and s.start < t.start <= s.end and t.end >= s.choices[0][0]:
                fail("nested-ending", "房内嵌套反复需人工复核。", **bars[t.start].loc)
    return {s.start:s for s in sections}


def destinations(bars, sections):
    targets = {}
    for i, b in enumerate(bars):
        for key in ("segno", "coda"):
            if key in b.marks:
                marker = (key, b.marks[key])
                if marker in targets:
                    fail("duplicate-marker", f"{key} {marker[1]!r} 有两个目标。", other_source=targets[marker]+1, **b.origins[key])
                targets[marker] = i
    edges = {}
    for i, b in enumerate(bars):
        for command, marker in [("dacapo",None), ("dalsegno","segno"), ("tocoda","coda")]:
            if command not in b.marks:
                continue
            target = targets.get((marker, b.marks[command])) if marker else 0
            if target is None:
                fail("missing-target", f"{command} 找不到 {marker} {b.marks[command]!r}。", **b.origins[command])
            if target == i:
                fail("self-jump", f"{command} 指回本小节。", **b.origins[command])
            if (target < i) != (command != "tocoda"):
                fail("jump-direction", f"{command} 的目标方向错误。", **b.origins[command])
            if any(s.start < target <= s.end for s in sections.values()):
                fail("jump-into-repeat", "跳入反复段内部，缺少其遍次上下文。", **b.origins[command])
            edges[i] = target
    return edges


def compile_route(root, limit=100000):
    bars = merge_score(root)
    sections = structure(bars)
    edges = destinations(bars, sections)
    stack, route, seen = [], [], set()
    reverse = [[] for _ in bars]
    used = set()
    pending = None
    pc, returned, reason = 0, False, "起奏"
    end_reason = "谱尾"
    while pc < len(bars):
        b = bars[pc]
        state = (pc, tuple((s.start,p) for s,p in stack), returned, frozenset(used), pending)
        if state in seen:
            fail("cycle", "回放状态再次出现。", performance=len(route)+1, **b.loc)
        if len(route) >= limit:
            fail("step-limit", f"路线超过 {limit} 个演奏小节。", performance=len(route)+1, **b.loc)
        seen.add(state)
        if pc in sections and (not stack or stack[-1][0].start != pc):
            s = sections[pc]
            stack.append((s, s.times if returned and s.after == "no" else 1))
        if stack:
            s, visit = stack[-1]
            if s.choices and pc == s.choices[0][0]:
                selected = next(c for c in s.choices if visit in c[2])
                pc = selected[0]
                reason += f" · 走 {','.join(map(str, selected[2]))} 房"
                b = bars[pc]
        count = len(route)+1
        reverse[pc].append(count)
        entry = {"step":count, "source":pc+1, "label":b.loc["label"], "occurrence":len(reverse[pc]),
                 "passes":[{"start":s.start+1, "pass":p, "total":s.times} for s,p in stack],
                 "arrival":reason}
        route.append(entry)
        m = b.marks
        command = next(iter(JUMPS.intersection(m)), None)
        active = command in ("dacapo", "dalsegno") and pc not in used or command in ("tocoda", "fine") and returned and pc not in used
        if active:
            if stack:
                fail("jump-inside-repeat", "跳转与当前反复段同时生效。", performance=count, **b.loc)
            if pending:
                origin, expected = pending
                if command != expected:
                    fail("continuation-conflict", f"回返后应遇到 {expected}，实际触发 {command}。",
                         jump_source=origin+1, performance=count, **b.origins[command])
                pending = None
            if command == "fine":
                end_reason = "Fine"
                break
            if "continue-to" in m:
                pending = (pc, m["continue-to"])
            used.add(pc)
            returned = True
            reason = {"dacapo":"D.C.", "dalsegno":"D.S.", "tocoda":"To Coda"}[command] + f" ← #{pc+1}"
            pc = edges[pc]
            continue
        if stack:
            s, visit = stack[-1]
            stop = next(c[1] for c in s.choices if visit in c[2]) if s.choices else s.back
            if pc == stop:
                if visit < s.times:
                    stack[-1] = (s, visit+1)
                    reason, pc = f"反复 {visit+1}/{s.times} ← #{pc+1}", s.start
                else:
                    stack.pop()
                    reason, pc = "反复段结束", s.end+1
                continue
        reason, pc = "顺行", pc+1
    if pending:
        origin, expected = pending
        fail("missing-continuation", f"回返后沿路线到达谱尾，未触发文字指定的 {expected}。",
             performance=len(route), **bars[origin].origins["continue-to"])
    return {"route":route, "measures":[{"source":i+1,"label":b.loc["label"],"steps":reverse[i]} for i,b in enumerate(bars)], "end":end_reason}


def show(route):
    print("演奏序    原谱序 / 谱号        出现次    到达原因")
    for r in route:
        print(f"{r['step']:>5}    #{r['source']:<5} {r['label']:<10} {r['occurrence']:>3}      {r['arrival']}")


def rehearsal_excerpt(book, address, count):
    match = re.fullmatch(r"([1-9]\d*):([1-9]\d*)", address)
    if not match:
        fail("excerpt-address", "起点格式为 原谱序号:出现次，例如 2:2。")
    source, occurrence = map(int, match.groups())
    if source > len(book["measures"]):
        fail("query-range", f"原谱只有 {len(book['measures'])} 个小节。")
    measure = book["measures"][source-1]
    if occurrence > len(measure["steps"]):
        fail("missing-occurrence", f"该小节在路线中共出现 {len(measure['steps'])} 次。",
             source=source, label=measure["label"], available_steps=measure["steps"])
    if count < 1:
        fail("excerpt-count", "片段小节数必须大于零。")
    start = measure["steps"][occurrence-1]
    rows = book["route"][start-1:start-1+count]
    at_end = rows[-1]["step"] == len(book["route"])
    return {"start_step":start, "requested":count, "played":len(rows), "route":rows,
            "end":book["end"] if at_end else "片段结束"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="把 MusicXML/MXL 展开为逐小节排练路书。")
    ap.add_argument("score", type=Path, help="原始 .musicxml、.xml 或 .mxl")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--step", type=int, help="演奏序号 → 原谱小节（从 1 起）")
    mode.add_argument("--source", type=int, help="原谱序号 → 每次出现（从 1 起）")
    mode.add_argument("--start-at", metavar="原谱序:出现次", help="从特定遍次抄出连续的排练片段")
    ap.add_argument("--count", type=int, help="排练片段的演奏小节数（默认 8）")
    ap.add_argument("--json", action="store_true", help="输出可保存的 JSON")
    args = ap.parse_args(argv)
    try:
        out = compile_route(read_score(args.score))
        rows = out["route"]
        if args.count is not None and args.start_at is None:
            fail("excerpt-mode", "--count 需与 --start-at 配合。")
        if args.start_at is not None:
            out = rehearsal_excerpt(out, args.start_at, 8 if args.count is None else args.count)
            rows = out["route"]
        elif args.step is not None or args.source is not None:
            by_step = args.step is not None
            n = args.step if by_step else args.source
            items = rows if by_step else out["measures"]
            if not 1 <= n <= len(items):
                fail("query-range", f"查询序号需在 1–{len(items)} 之间。")
            out = items[n-1]
            rows = [out] if by_step else [rows[i-1] for i in out["steps"]]
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        elif rows:
            show(rows)
            if "end" in out:
                print(f"共 {len(rows)} 个演奏小节 · {out['end']}")
        else:
            print(f"原谱 #{out['source']}（谱号 {out['label']}）在该路线中未演奏。")
    except (ScoreError, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        detail = exc.detail if isinstance(exc, ScoreError) else {"error":"file-read", "message":str(exc)}
        print(json.dumps(detail, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
