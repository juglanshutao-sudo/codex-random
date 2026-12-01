#!/usr/bin/env python3
"""Restore a sequential stream of rolling caption windows to an editorial transcript."""
import argparse
from dataclasses import dataclass
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

TIME = r"(?:(?:\d{2,}):)?[0-5]\d:[0-5]\d[.,]\d{3}"
RANGE = re.compile(rf"({TIME})[ \t]+-->[ \t]+({TIME})(?:[ \t]+(.*))?")
MARKUP = re.compile(rf"<(?:{TIME}|/?(?:c(?:\.[^<>\s]+)*|b|u|i|lang(?:\s+[^<>]+)?|v))>")
VOICE = re.compile(r"<v(?:\.[^<>\s]+)*\s+([^<>]+)>")


@dataclass
class Window:
    start: int
    end: int
    lines: list
    key: str
    settings: str


def millis(s):
    parts = s.replace(",", ".").replace(".", ":").split(":")
    if len(parts) == 3:
        parts.insert(0, "0")
    h, m, sec, ms = map(int, parts)
    return ((h * 60 + m) * 60 + sec) * 1000 + ms


def stamp(ms):
    total, sub = divmod(ms, 1000)
    minutes, sec = divmod(total, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{sec:02},{sub:03}"


def plain(line):
    line = VOICE.sub(lambda m: m[1] + ": ", line)
    return " ".join(html.unescape(MARKUP.sub("", line)).split())


def read_windows(raw):
    """Keep source line numbers. A space-only VTT payload row is an empty display cell."""
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    blocks, block = [], []
    for n, line in enumerate([*text.split("\n"), ""], 1):
        if line != "":
            block.append((n, line))
        elif block:
            blocks.append(block)
            block = []
    vtt = bool(blocks and re.fullmatch(r"WEBVTT(?:[ \t].*)?", blocks[0][0][1]))
    if vtt:
        header = blocks.pop(0)
        if any("-->" in row for _, row in header):
            raise ValueError("missing blank line after WEBVTT header")
        if any(row.startswith("Region:") for _, row in header):
            raise ValueError("native WebVTT regions contain rendering instructions; supply a snapshot export")
    windows = []
    for rows in blocks:
        first = rows[0][1]
        if vtt and (re.match(r"^NOTE(?:[ \t]|$)", first) or first == "STYLE"):
            continue
        if vtt and first == "REGION":
            raise ValueError("native WebVTT regions contain rendering instructions; supply a snapshot export")
        timing = 0 if "-->" in first else 1
        match = RANGE.fullmatch(rows[timing][1].strip()) if len(rows) > timing else None
        if not match:
            raise ValueError(f"line {rows[0][0]}: expected cue timing and a blank line between cues")
        start, end = map(millis, match.group(1, 2))
        if end <= start or (windows and start < windows[-1].end):
            raise ValueError(f"line {rows[timing][0]}: snapshot intervals must have positive length and never overlap")
        settings = match[3] or ""
        if any(setting.startswith("region:") for setting in settings.split()):
            raise ValueError(f"line {rows[timing][0]}: export one sequential stream of snapshots")
        payload = []
        for n, line in rows[timing+1:]:
            if "-->" in line and RANGE.fullmatch(line.strip()):
                raise ValueError(f"line {n}: missing blank line between cues")
            content = plain(line)
            if content:
                payload.append((n, content))
        windows.append(Window(start, end, payload, first if timing else "", settings))
    if not windows:
        raise ValueError("no timed snapshot windows found")
    return windows


def overlap(a, b):
    for n in range(min(len(a), len(b)), 0, -1):
        if a[-n:] == b[:n]:
            return n
    return 0


def reconstruct(raw, gap=0, bridge=50):
    windows = read_windows(raw)
    lines, groups, decisions = [], [], []
    previous_text, previous_ids, previous = [], [], None
    for number, win in enumerate(windows, 1):
        words = [s for _, s in win.lines]
        close = (previous is not None and win.start - previous.end <= gap
                 and previous.settings == win.settings)
        n = overlap(previous_text, words) if close else 0
        note = None
        if n and words == previous_text:
            if win.end - win.start > bridge:
                n = 0
                note = "identical consecutive windows: retained as possible repeated speech"
            else:
                note = "short identical window: treated as a display hold"
        ids = list(previous_ids[-n:]) if n else []
        for pos, (source_line, content) in enumerate(win.lines):
            if pos >= n:
                ids.append(len(lines) + 1)
                lines.append(dict(id=ids[-1], text=content, observations=[]))
            occurrence = lines[ids[pos] - 1]
            occurrence["observations"].append(dict(window=number, source_line=source_line,
                                                  start_ms=win.start, end_ms=win.end))
        if len(ids) > n:
            groups.append(dict(start_ms=win.start, end_ms=win.end, line_ids=ids[n:]))
        elif groups and ids:
            groups[-1]["end_ms"] = win.end
        decisions.append(dict(window=number, cue_id=win.key, start_ms=win.start,
                              end_ms=win.end, carried=n, line_ids=ids, review=note))
        previous_text, previous_ids, previous = words, ids, win
    return dict(source_sha256=hashlib.sha256(raw).hexdigest(),
                gap_ms=gap, bridge_ms=bridge, windows=decisions, lines=lines, cues=groups)


def files(report):
    lines = report["lines"]
    transcript = "".join(line["text"] + "\n" for line in lines)
    blocks = []
    for n, cue in enumerate(report["cues"], 1):
        body = "\n".join(lines[i-1]["text"] for i in cue["line_ids"])
        blocks.append(f"{n}\n{stamp(cue['start_ms'])} --> {stamp(cue['end_ms'])}\n{body}\n")
    return {"transcript.txt": transcript, "captions.srt": "\n".join(blocks),
            "audit.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n"}


def bundle(outputs):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name, content in outputs.items():
            entry = zipfile.ZipInfo(name)
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, content.encode("utf-8"))
    return buffer.getvalue()


def save_new(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as dst:
        tmp = dst.name
    try:
        Path(tmp).write_bytes(data)
        os.link(tmp, path)
    finally:
        os.unlink(tmp)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 VTT or SRT sequential display snapshots")
    parser.add_argument("-f", "--format", choices=["text","srt","audit","bundle"], default="text")
    parser.add_argument("-o", "--output", type=Path, help="new file (stdout by default)")
    parser.add_argument("--gap-ms", type=int, default=0, help="largest gap across which rows can carry (default 0)")
    parser.add_argument("--bridge-ms", type=int, default=50, help="maximum duration of an identical display hold (default 50)")
    args = parser.parse_args(argv)
    if min(args.gap_ms, args.bridge_ms) < 0:
        parser.error("gap and bridge durations must be nonnegative")
    if args.format == "bundle" and not args.output:
        parser.error("bundle requires -o FILE")
    try:
        report = reconstruct(args.source.read_bytes(), args.gap_ms, args.bridge_ms)
        outputs = files(report)
        names = dict(text="transcript.txt", srt="captions.srt", audit="audit.json")
        data = bundle(outputs) if args.format == "bundle" else outputs[names[args.format]].encode("utf-8")
        if args.output:
            save_new(args.output, data)
        else:
            sys.stdout.buffer.write(data)
        flagged = sum(bool(window["review"]) for window in report["windows"])
        print(f"{len(report['windows'])} snapshot(s), {len(report['lines'])} recovered row(s), "
              f"{flagged} review note(s)", file=sys.stderr)
    except (OSError, ValueError) as error:
        parser.exit(2, f"rollup: {error}\n")


if __name__ == "__main__":
    main()
