"""磁带翻面单 — ordered two-side cassette planning. Time unit is the millisecond."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata


@dataclass(frozen=True)
class Track:
    title: str
    duration: int
    gap: int
    group: str | None


@dataclass(frozen=True)
class Side:
    capacity: int
    head: int
    tail: int


@dataclass(frozen=True)
class Album:
    title: str
    tracks: tuple[Track, ...]
    sides: dict[str, Side]


def duration(value, where, positive=False):
    match = re.fullmatch(r"([0-9]{1,6}):([0-5][0-9])(?:\.([0-9]{1,3}))?", value) if isinstance(value, str) else None
    if not match:
        raise ValueError(f"{where} 请输入 分:秒 或 分:秒.毫秒，如 3:07.125")
    m, s, fraction = match.groups()
    ms = (int(m) * 60 + int(s)) * 1000 + int((fraction or "").ljust(3, "0"))
    if positive and not ms:
        raise ValueError(f"{where} 时长必须大于零")
    return ms


def stamp(ms):
    minutes, part = divmod(abs(ms), 60000)
    seconds, fraction = divmod(part, 1000)
    return f"{'-' if ms < 0 else ''}{minutes}:{seconds:02}.{fraction:03}"


def fields(raw, where, required, optional=()):
    if not isinstance(raw, dict):
        raise ValueError(f"{where} 应为对象")
    missing = set(required) - raw.keys()
    extra = raw.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"{where} 字段错误，缺少 {sorted(missing)}，多出 {sorted(extra)}")


def label(value, where):
    if (not isinstance(value, str) or not value.strip()
            or any(unicodedata.category(c) in {"Cc", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError(f"{where} 应为单行非空文字")
    return value.strip()


def read_album(raw):
    fields(raw, "根对象", {"title", "sides", "tracks"}, {"default_gap"})
    title = label(raw["title"], "title")
    default_gap = duration(raw.get("default_gap", "0:00"), "default_gap")
    fields(raw["sides"], "sides", {"A", "B"})
    sides = {}
    for name, side in raw["sides"].items():
        fields(side, name, {"capacity"}, {"head", "tail"})
        sides[name] = Side(duration(side["capacity"], f"{name}.capacity", True),
                           duration(side.get("head", "0:00"), f"{name}.head"),
                           duration(side.get("tail", "0:00"), f"{name}.tail"))
    rows = raw["tracks"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("tracks 至少需要一首曲目")
    tracks, seen = [], set()
    for i, row in enumerate(rows, 1):
        where = f"tracks[{i}]"
        fields(row, where, {"title", "duration"}, {"group", "gap_after"})
        group = label(row["group"], f"{where}.group") if "group" in row else None
        if group and (not tracks or group != tracks[-1].group):
            if group in seen:
                raise ValueError(f"{where} 曲组 {group} 的曲目必须连续")
            seen.add(group)
        gap = default_gap
        if "gap_after" in row:
            gap = duration(row["gap_after"], f"{where}.gap_after")
            if i == len(rows) and gap:
                raise ValueError(f"{where} 末曲后的留白请填在 B 面 tail")
        tracks.append(Track(label(row["title"], f"{where}.title"),
                            duration(row["duration"], f"{where}.duration", True),
                            gap if i < len(rows) else 0, group))
    return Album(title, tuple(tracks), sides)


def stock_capacity(stock):
    if not isinstance(stock, str) or not re.fullmatch(r"C[1-9][0-9]{0,2}", stock):
        raise ValueError("带长请填 C1 至 C999 的标称总分钟数，如 C45")
    return int(stock[1:]) * 30000


def ranked(c):
    a, b = c["a_remaining_ms"], c["b_remaining_ms"]
    over_a, over_b = max(0, -a), max(0, -b)
    return max(over_a, over_b), over_a+over_b, abs(a-b), -min(a, b), c["after"]


def side_sheet(tracks, side, first):
    clock = side.head
    cues = []
    for i, track in enumerate(tracks):
        end = clock + track.duration
        gap = track.gap if i + 1 < len(tracks) else 0
        cues.append(dict(track=first+i, title=track.title, group=track.group, start_ms=clock,
                         end_ms=end, duration_ms=track.duration, gap_after_ms=gap))
        clock = end + gap
    used = clock + side.tail
    return dict(capacity_ms=side.capacity, head_ms=side.head, tail_ms=side.tail,
                used_ms=used, remaining_ms=side.capacity-used, cues=cues)


def plan(album, stock=None):
    tracks, sides = album.tracks, album.sides
    if stock is not None:
        cap = stock_capacity(stock)
        sides = {name: Side(cap, side.head, side.tail) for name, side in sides.items()}
    a, b = sides["A"], sides["B"]
    full = sum(t.duration+t.gap for t in tracks)
    candidates = []
    best = None
    elapsed = 0
    for cut, (track, following) in enumerate(zip(tracks, tracks[1:]), 1):
        elapsed += track.duration
        if track.group and track.group == following.group:
            candidates.append(dict(after=cut, locked_group=track.group))
        else:
            right = full - elapsed - track.gap
            c = dict(after=cut, a_remaining_ms=a.capacity-a.head-a.tail-elapsed,
                     b_remaining_ms=b.capacity-b.head-b.tail-right,
                     skipped_gap_ms=track.gap)
            candidates.append(c)
            if best is None or ranked(c) < ranked(best):
                best = c
        elapsed += track.gap
    result = dict(schema_version=1, title=album.title, status="no_boundary",
                  split_after=None, minimum_extension_ms=None, candidates=candidates)
    if best is None:
        return result
    cut = best["after"]
    extension = ranked(best)[0]
    result.update(status="over_capacity" if extension else "fits", split_after=cut,
                  skipped_gap_ms=best["skipped_gap_ms"], minimum_extension_ms=extension,
                  sides={"A": side_sheet(tracks[:cut], a, 1),
                         "B": side_sheet(tracks[cut:], b, cut+1)})
    return result


def format_sheet(result, show_all):
    lines = [f"磁带翻面单  |  {result['title']}"]
    status = result["status"]
    if status == "no_boundary":
        lines.append("无可用翻面点。每面至少需一首，单曲或同组连续曲目无法拆开。")
    else:
        cut = result["split_after"]
        if status == "over_capacity":
            extra = stamp(result["minimum_extension_ms"])
            lines.append(f"无法录入当前带长。以下为最接近的排法，两面预算各增加 {extra} 即可容纳。")
        a, b = (result["sides"][s] for s in "AB")
        lines.append(f"第 {cut} 曲《{a['cues'][-1]['title']}》后翻面，B 面从《{b['cues'][0]['title']}》开始。")
        lines.append(f"翻面处跳过曲间隔 {stamp(result['skipped_gap_ms'])}。")
        for name in "AB":
            side = result["sides"][name]
            spare = side["remaining_ms"]
            use = stamp(side["used_ms"])
            capacity = stamp(side["capacity_ms"])
            lines.extend(["", f"{name} 面  |  占用 {use} / 面长 {capacity}  |  "
                          f"{'余量' if spare >= 0 else '超时'} {stamp(abs(spare))}",
                          f"首留 {stamp(side['head_ms'])}  尾留 {stamp(side['tail_ms'])}",
                          "曲序  起点 → 终点        曲名  /  曲后间隙"])
            for cue in side["cues"]:
                group = f" 〔{cue['group']}〕" if cue["group"] else ""
                lines.append(f"{cue['track']:>2}   {stamp(cue['start_ms'])} → {stamp(cue['end_ms'])}"
                             f"   {cue['title']}{group}  /  {stamp(cue['gap_after_ms'])}")
    if status != "fits" or show_all:
        lines.extend(["", "逐界核算（正数为余量，负数为超时）"])
        if not result["candidates"]:
            lines.append("单曲，候选曲间边界为 0。")
        for c in result["candidates"]:
            note = (f"受曲组《{c['locked_group']}》保护" if "locked_group" in c
                    else f"A {stamp(c['a_remaining_ms'])}   B {stamp(c['b_remaining_ms'])}")
            lines.append(f"第 {c['after']} 曲后  {note}")
    return "\n".join(lines)


def unique_fields(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError(f"JSON 重复字段 {name!r}")
        obj[name] = value
    return obj


def load_album(path):
    source = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
    return read_album(json.loads(source, object_pairs_hook=unique_fields))


def seconds(ms):
    return f"{ms // 1000}.{ms % 1000:03}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="保留曲序及曲组，计算双面磁带的录制顺序、翻面点和余量。")
    parser.add_argument("album", help="UTF-8 JSON 曲单路径，- 从标准输入读取")
    parser.add_argument("--stock", help="以标称总分钟数覆盖两面容量，例如 C45 为每面 22:30")
    parser.add_argument("--all", action="store_true", help="在录制单下列出每个候选分界")
    parser.add_argument("--format", choices=["sheet", "json", "labels-a", "labels-b"], default="sheet",
                        help="录制单、毫秒 JSON 或某一面的 Audacity 标签 TSV")
    args = parser.parse_args(argv)
    try:
        result = plan(load_album(args.album), args.stock)
        if args.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.format.startswith("labels"):
            if result["status"] != "fits":
                print("当前曲单无可录方案，无法导出标签。请查看录制单。", file=sys.stderr)
                return 1
            name = args.format[-1].upper()
            for i, cue in enumerate(result["sides"][name]["cues"], 1):
                print(seconds(cue["start_ms"]), seconds(cue["end_ms"]), f"{name}{i:02} {cue['title']}", sep="\t")
        else:
            print(format_sheet(result, args.all))
        return 0 if result["status"] == "fits" else 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f"无法编排：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
