"""Compile two independently edited poetry tracks into one shared beat clock."""
import argparse
import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROLES = ("A", "B")


class ScoreError(ValueError):
    pass


@dataclass(frozen=True)
class Event:
    beat: int
    n: int
    role: str
    kind: str
    text: str = ""


@dataclass
class Block:
    scene: int
    anchor: dict
    start: int
    end: int
    events: list


def require(condition, place, message):
    if not condition:
        raise ScoreError(f"{place} · {message}")


def count(n):
    return type(n) is int and n > 0


def word(value):
    return isinstance(value, str) and bool(value.strip())


def read_lines(rows, where):
    require(isinstance(rows, list) and rows, where, "缺少行")
    for line, item in enumerate(rows, 1):
        loc = f"{where} 第{line}行"
        require(isinstance(item, list) and len(item) == 2, loc, "行应为 [拍长, 台词或null]")
        beats, words = item
        require(count(beats), loc, "拍长须为正整数")
        require(words is None or word(words), loc, "休止使用 null，台词须有文字")
    return rows


def compile_score(book, variant=False):
    require(count(book.get("bpm")), "总谱", "速度须为正整数")
    scenes = book.get("scenes")
    require(isinstance(scenes, list) and scenes, "总谱", "缺少场次")
    blocks, seen, cursor = [], set(), 1
    change = book.get("variant") if variant else None
    changed = False
    for s, scene in enumerate(scenes, 1):
        place = f"第{s}场"
        anchors = scene.get("anchors")
        require(isinstance(anchors, list) and anchors, place, "缺少会合点")
        for role in ROLES:
            require(isinstance(scene.get(role), list) and len(scene[role]) == len(anchors),
                    f"{place} {role}", "分段数与会合点数不同")
        for i, anchor in enumerate(anchors):
            here = f"{place} 第{i+1}段"
            key = anchor.get("id")
            require(word(key) and key not in seen, here, "会合编号缺失或重复")
            seen.add(key)
            caller = anchor.get("voice")
            require(caller in ROLES and word(anchor.get("call")), here, "缺少发令声部或听得见的提示词")
            require(count(anchor.get("call_beats")) and count(anchor.get("together_beats")), here, "提示或共读拍长无效")
            events, ends, unisons = [], {}, {}
            for role in ROLES:
                loc = f"{here} {role}"
                part = scene[role][i]
                require(part.get("to") == key, loc, f"会合点错序，应为 {key}")
                unisons[role] = part.get("together")
                require(word(unisons[role]), loc, "缺少共读文字")
                rows = read_lines(part.get("lines"), loc)
                if change and (s, key) == (change.get("scene"), change.get("anchor")):
                    alternative = read_lines(change.get(role), loc + " 变奏")
                    require([line[1] for line in rows if line[1]] == [line[1] for line in alternative if line[1]], loc, "节奏变奏改变了诗句")
                    rows, changed = alternative, True
                beat = cursor
                for n, words in rows:
                    events.append(Event(beat, n, role, "say" if words else "rest", words or ""))
                    beat += n
                ends[role] = beat
            require(unisons["A"] == unisons["B"], here, f"两份共读文字冲突，A={unisons['A']} B={unisons['B']}")
            join = max(ends.values())
            for role, last in ends.items():
                if last < join:
                    events.append(Event(last, join-last, role, "rest"))
            events.append(Event(join, anchor["call_beats"], caller, "call", anchor["call"]))
            join += anchor["call_beats"]
            events.append(Event(join, 1, "AB", "inhale"))
            join += 1
            events.append(Event(join, anchor["together_beats"], "AB", "unison", unisons["A"]))
            end = join + anchor["together_beats"]
            blocks.append(Block(s, anchor, cursor, end, sorted(events, key=lambda e: (e.beat,e.role))))
            cursor = end
    if variant:
        require(changed, "变奏", "找不到指定场次与会合点")
    return blocks


def part(block, role):
    for e in block.events:
        if e.role in (role, "AB"):
            yield e
        elif e.kind == "call":
            yield Event(e.beat, e.n, role, "listen", e.text)


def as_text(book, blocks, mode):
    rows = [book["title"], f'{book["bpm"]} 拍/分 · 拍号从全剧第 1 拍连续计数。']
    for b in blocks:
        key = b.anchor["id"]
        rows.append(f'\n第{b.scene}场 {book["scenes"][b.scene-1]["title"]}  /  会合 {key}')
        if mode == "parallel":
            rows.append("起拍  关店的人                         迟来的客人")
            for beat in sorted({e.beat for e in b.events}):
                shared = next((e for e in b.events if e.beat == beat and e.role == "AB"), None)
                if shared:
                    rows.append(f'{beat:03}   ── 双声部  {describe(shared)}  ({shared.n} 拍)')
                    continue
                tracks = []
                for role in ROLES:
                    events = [e for e in part(b, role) if e.beat == beat]
                    tracks.append(" / ".join(describe(e) for e in events) or "·")
                cell_width = sum(2 if unicodedata.east_asian_width(c) in ("W","F") else 1 for c in tracks[0])
                rows.append(f'{beat:03}   {tracks[0]}' + " "*max(2,36-cell_width) + "│  " + tracks[1])
        elif mode == "beats":
            for beat in range(b.start, b.end):
                events = [e for e in b.events if e.beat <= beat < e.beat+e.n]
                sounds = [f'{e.role} {describe(e)}' if e.beat == beat else f'{e.role} …' for e in events]
                rows.append(f'{beat:03}  ' + "  |  ".join(sounds))
        else:
            events = part(b, mode) if mode in ROLES else b.events
            for e in events:
                rows.append(f'{e.beat:03} +{e.n:<2} {e.role:2} {describe(e)}')
    rows.append(f'\n收声 · 共 {blocks[-1].end-1} 拍')
    return "\n".join(rows)+"\n"


def describe(e):
    return {"rest":"〔休〕", "inhale":"〔一起吸气〕", "call":"发令 "+e.text,
            "listen":"听令 "+e.text, "unison":"齐读 "+e.text, "say":e.text}[e.kind]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, default=ROOT/"score.json")
    parser.add_argument("--variant", action="store_true")
    parser.add_argument("--read", choices=["A","B","interleaved","parallel","beats"], default="interleaved")
    args = parser.parse_args()
    try:
        source = load(args.score)
        print(as_text(source, compile_score(source,args.variant),args.read),end="")
    except (ScoreError, OSError, json.JSONDecodeError) as error:
        parser.exit(2, str(error)+"\n")
