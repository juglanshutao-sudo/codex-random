#!/usr/bin/env python3
"""钟楼谱局 — 逐行编排换钟触段，查重并生成排练 MIDI。"""
import argparse
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
from dataclasses import dataclass
from notation import BELLS, apply, compile_lead, permutation

MAX_CHANGES = 50000
MAX_BYTES = 262144


def fields(obj, allowed, required, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} 应为对象")
    extra = obj.keys() - set(allowed)
    missing = set(required) - obj.keys()
    if missing or extra:
        raise ValueError(f"{where} 缺少字段 {sorted(missing)}，未识别字段 {sorted(extra)}")


def label(text, where):
    if not isinstance(text, str) or not re.fullmatch(r"[\w][\w .-]{0,79}", text):
        raise ValueError(f"{where} 需要 1–80 个字符的名称，可使用汉字、字母、数字、空格、点、下划线或短横线")
    return text


def number(value, low, high, where):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{where} 应为 {low}–{high} 的整数")
    return value


@dataclass(frozen=True)
class Stroke:
    row: str
    lead: int
    step: int
    method: str
    call: str
    mark: str
    say: str = ""
    say_place: int = 0


def compose(spec):
    fields(spec, ("title","stage","methods","touch","bpm"), ("title","stage","methods","touch"), "作品")
    title = label(spec["title"], "title")
    stage = number(spec["stage"], 3, 12, "stage")
    bpm = number(spec.get("bpm", 90), 30, 240, "bpm")
    if not isinstance(spec["methods"], dict) or not spec["methods"]:
        raise ValueError("methods 须含至少一个方法")
    methods = {}
    for name, method in spec["methods"].items():
        label(name, "方法名")
        fields(method, ("pn","calls","announce"), ("pn",), name)
        calls = method.get("calls", {})
        if not isinstance(calls, dict) or "plain" in calls:
            raise ValueError(f"{name}.calls 须为对象，plain 为保留字")
        try:
            changes = compile_lead(method["pn"], stage)
            announce_step, announce_place = 0, 0
            if "announce" in method:
                announce = method["announce"]
                fields(announce, ("rows_before","place"), ("rows_before","place"), "announce")
                before = number(announce["rows_before"], 1, len(changes)-1, "announce.rows_before")
                announce_step = len(changes) - before
                announce_place = number(announce["place"], 1, stage, "announce.place")
            endings = {"plain": changes[-1]}
            for call, mark in calls.items():
                label(call, "call 名")
                if not isinstance(mark, str):
                    raise ValueError(f"{call} 需要单个变换记号")
                endings[call] = (mark, permutation(mark, stage))
        except ValueError as err:
            raise ValueError(f"方法 {name}：{err}") from err
        methods[name] = changes, endings, announce_step, announce_place
    if not isinstance(spec["touch"], list) or not spec["touch"]:
        raise ValueError("touch 须为非空的 lead 段列表")
    rounds = BELLS[:stage]
    trace = [Stroke(rounds, 0, 0, "", "", "")]
    heads = []
    row = rounds
    lead = 0
    for line, segment in enumerate(spec["touch"], 1):
        where = f"touch[{line-1}]"
        fields(segment, ("method","call","repeat"), ("method",), where)
        name = label(segment["method"], where + ".method")
        call = label(segment.get("call", "plain"), where + ".call")
        if name not in methods or call not in methods[name][1]:
            raise ValueError(f"{where} 引用了未知方法或 call：{name} / {call}")
        changes, endings, announce_step, announce_place = methods[name]
        repeat = number(segment.get("repeat", 1), 1, MAX_CHANGES, where + ".repeat")
        if len(trace)-1 + len(changes)*repeat > MAX_CHANGES:
            raise ValueError(f"作品超过 {MAX_CHANGES} 变换")
        sequence = [*changes[:-1], endings[call]]
        for _ in range(repeat):
            lead += 1
            for step, (mark, moves) in enumerate(sequence, 1):
                row = apply(row, moves)
                say = call if step == announce_step and call != "plain" else ""
                trace.append(Stroke(row, lead, step, name, call if step == len(sequence) else "",
                                    mark, say, announce_place if say else 0))
            heads.append(dict(lead=lead, change=len(trace)-1, row=row, method=name, call=call))
    closed = row == rounds
    first = {}
    collisions = []
    for i, stroke in enumerate(trace):
        if closed and i == len(trace)-1:
            break
        if stroke.row in first:
            collisions.append(dict(row=stroke.row, first=first[stroke.row], again=i))
        else:
            first[stroke.row] = i
    report = dict(title=title, stage=stage, bpm=bpm, changes=len(trace)-1, closed=closed,
                  distinct_rows=len(first), duplicate_occurrences=len(collisions),
                  first_repeat=collisions[0] if collisions else None, lead_heads=heads,
                  status="false" if collisions else ("true-closed" if closed else "unique-open"))
    return trace, report


def variable_length(value):
    result = [value & 127]
    value >>= 7
    while value:
        result.append(128 | (value & 127))
        value >>= 7
    return bytes(reversed(result))


def midi(trace, stage, bpm, follow=None):
    # 480 ticks per quarter, four equally spaced blows per quarter.
    scale = [0, 2, 4, 5, 7, 9, 11]
    def pitch(bell):
        degree = stage - 1 - BELLS.index(bell)
        return 48 + 12 * (degree // 7) + scale[degree % 7]
    track = bytearray(b"\x00\xff\x51\x03" + round(60_000_000 / bpm).to_bytes(3, "big"))
    track.extend(b"\x00\xc0\x0e")  # General MIDI tubular bells
    if follow:
        track.extend(b"\x00\xc1\x09")  # Glockenspiel for the followed bell
    delay = 0
    for i, stroke in enumerate(trace):
        # Row 0 is a backstroke before the first handstroke of the touch.
        if i % 2:
            delay += 120
        for place, bell in enumerate(stroke.row, 1):
            warning = bool(stroke.say) and place == stroke.say_place
            if warning:
                cue = stroke.say.encode("utf-8")
                track.extend(variable_length(delay) + b"\xff\x07" + variable_length(len(cue)) + cue)
                delay = 0
            note = pitch(bell)
            # In the practice mix one woodblock strike marks the instant to speak.
            if warning and follow:
                track.extend(b"\x00\x99\x4c\x59")
            channel = 1 if bell == follow else 0
            velocity = 85
            if follow:
                velocity = 106 if channel == 1 else 52
            track.extend(variable_length(delay) + bytes([0x90 | channel, note, velocity]))
            track.extend(bytes([90, 0x80 | channel, note, 0]))
            if warning and follow:
                track.extend(b"\x00\x89\x4c\x00")
            delay = 30
    track.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + struct.pack(">I",len(track)) + track


def practice_sheet(trace, bell):
    lines = ["change\tstroke\tlead\tmethod\tbell\tplace\tmovement\tstrike_after\tsay\tsay_place\tcall_effect\trow"]
    last_place = None
    for i, s in enumerate(trace):
        place = s.row.index(bell) + 1
        if last_place is None:
            movement = "起始"
        else:
            movement = {-1:"向前", 0:"留位", 1:"向后"}[place - last_place]
        predecessor = s.row[place - 2] if place > 1 else "领头"
        lines.append("\t".join(map(str, (i, "H" if i%2 else "B", s.lead, s.method, bell, place,
                                         movement, predecessor, s.say, s.say_place or "", s.call, s.row))))
        last_place = place
    return "\n".join(lines) + "\n"


def export(dest, trace, report, follow=None):
    if follow is not None and (len(follow) != 1 or follow not in trace[0].row):
        raise ValueError(f"跟钟须填一个钟号，当前可用 {trace[0].row}")
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"输出目录已存在，请使用新的目录：{dest}")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir()
        (bundle/"proof.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        with (bundle/"rows.tsv").open("w", encoding="utf-8", newline="\n") as f:
            f.write("change\tstroke\tlead\tstep\tmethod\tcall\tpn\trow\tsay\tsay_place\n")
            for i, s in enumerate(trace):
                f.write(f"{i}\t{'H' if i%2 else 'B'}\t{s.lead}\t{s.step}\t{s.method}\t{s.call}\t{s.mark}\t{s.row}\t{s.say}\t{s.say_place or ''}\n")
        (bundle/"touch.mid").write_bytes(midi(trace, report["stage"], report["bpm"]))
        if follow:
            (bundle/"practice.tsv").write_text(practice_sheet(trace, follow), encoding="utf-8")
            (bundle/"practice.mid").write_bytes(midi(trace, report["stage"], report["bpm"], follow))
        bundle.rename(dest)


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"JSON 字段重复：{key}")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, desc in [("prove","核对每一行，输出 JSON 证明"), ("render","导出行谱、证明与 MIDI")]:
        cmd = commands.add_parser(name, help=desc)
        cmd.add_argument("score", type=Path, help="UTF-8 JSON 编排")
        if name == "render":
            cmd.add_argument("--follow", metavar="钟号", help="另导出该钟的走位谱与突出其音色的练习 MIDI")
            cmd.add_argument("output", type=Path, help="新建的输出目录，其父目录须已存在")
    args = parser.parse_args(argv)
    try:
        with args.score.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f"输入超过 {MAX_BYTES} 字节")
        spec = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        trace, report = compose(spec)
        if args.command == "render":
            export(args.output, trace, report, args.follow)
            print(f"{report['changes']} 变换 · {report['status']} · {args.output}")
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["status"] == "true-closed" else 1
    except (ValueError, OSError, RecursionError) as err:
        print(f"编排错误：{err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
