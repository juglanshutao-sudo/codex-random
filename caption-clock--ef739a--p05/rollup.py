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
VOICE = re.compile(r"<v(?:\.[^<>\s]+)*\s+([^<>]+)>|</v>")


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


@dataclass
class Row:
    body: str
    voices: tuple

    def matches(self, other):
        return self.body == other.body and all(
            not left or not right or left == right
            for left, right in zip(self.voices, other.voices)
        )

    def with_attribution(self, other):
        return Row(self.body, tuple(a or b for a, b in zip(self.voices, other.voices)))

    def display(self):
        parts = []
        last = None
        for ch, speaker in zip(self.body, self.voices):
            if not ch.isspace() and speaker != last:
                if speaker:
                    if parts and parts[-1] != " ":
                        parts.append(" ")
                    parts.append(speaker + ": ")
                last = speaker
            parts.append(ch)
        return "".join(parts)


def parse_row(line, speaker):
    """WebVTT voice spans can surround several rows inside a single cue."""
    text, voices = [], []

    def append(fragment):
        for char in html.unescape(MARKUP.sub("", fragment)):
            if char.isspace():
                if text and text[-1] != " ":
                    text.append(" ")
                    voices.append(None)
            else:
                text.append(char)
                voices.append(speaker)

    pos = 0
    for tag in VOICE.finditer(line):
        append(line[pos:tag.start()])
        speaker = " ".join(html.unescape(tag[1]).split()) if tag[1] else None
        pos = tag.end()
    append(line[pos:])
    if text and text[-1] == " ":
        text.pop()
        voices.pop()
    return Row("".join(text), tuple(voices)), speaker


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
        speaker = None
        for n, line in rows[timing+1:]:
            if "-->" in line and RANGE.fullmatch(line.strip()):
                raise ValueError(f"line {n}: missing blank line between cues")
            content, speaker = parse_row(line, speaker)
            if content.body:
                payload.append((n, content))
        windows.append(Window(start, end, payload, first if timing else "", settings))
    if not windows:
        raise ValueError("no timed snapshot windows found")
    return windows


def overlap(a, b):
    for n in range(min(len(a), len(b)), 0, -1):
        if all(x.matches(y) for x, y in zip(a[-n:], b[:n])):
            return n
    return 0


REVIEW_FORMAT = "caption-clock-review/1"


def load_decisions(sheet, digest, gap, bridge):
    if sheet is None:
        return {}
    if not isinstance(sheet, dict) or sheet.get("format") != REVIEW_FORMAT:
        raise ValueError("expected a caption-clock-review/1 worksheet generated with -f review")
    if sheet.get("source_sha256") != digest:
        raise ValueError("worksheet source SHA-256 differs from input")
    if any(type(sheet.get(key)) is not int or sheet[key] != value
           for key, value in [("gap_ms", gap), ("bridge_ms", bridge)]):
        raise ValueError("worksheet gap_ms or bridge_ms differs from run")
    return parse_entries(sheet.get("windows"))


def parse_entries(entries):
    if not isinstance(entries, list):
        raise ValueError("worksheet windows and generated_with must be lists")
    decisions = {}
    for row in entries:
        if not isinstance(row, dict) or type(row.get("window")) is not int:
            raise ValueError("worksheet requires integer window numbers")
        number = row["window"]
        if number in decisions:
            raise ValueError(f"window {number}: duplicate worksheet entry")
        if "decision" not in row or row["decision"] not in (None, "hold", "repeat"):
            raise ValueError(f"window {number}: decision must be null, hold, or repeat")
        decisions[number] = row["decision"]
    return decisions


def reconstruct(raw, gap=0, bridge=50, sheet=None):
    digest = hashlib.sha256(raw).hexdigest()
    choices = load_decisions(sheet, digest, gap, bridge)
    windows = read_windows(raw)
    if sheet is not None:
        # Regenerate the worksheet's original context before applying the editor's changes.
        # A decision can change speaker attribution, hence the set of later ambiguous rows.
        basis = parse_entries(sheet.get("generated_with", []))
        if any(value is None for value in basis.values()):
            raise ValueError("generated_with may contain only applied decisions")
        prior = recover(windows, gap, bridge, basis)
        offered = {w["window"] for w in prior["windows"] if w["suggested"] or w["decision"]}
    report = recover(windows, gap, bridge, choices)
    if sheet is not None:
        # Older worksheets stored no generation context. They can also contain windows
        # exposed by their own preceding edits when they were refreshed in the old CLI.
        if "generated_with" not in sheet:
            offered.update(w["window"] for w in report["windows"] if w["suggested"])
        unrelated = choices.keys() - offered
        if unrelated:
            raise ValueError(f"worksheet references non-ambiguous or absent windows: {sorted(unrelated)}")
    return dict(source_sha256=digest, gap_ms=gap, bridge_ms=bridge, **report)


def recover(windows, gap, bridge, choices):
    choices = choices.copy()
    lines, groups, decisions = [], [], []
    previous_text, previous_ids, previous = [], [], None
    for number, win in enumerate(windows, 1):
        words = [s for _, s in win.lines]
        close = (previous is not None and win.start - previous.end <= gap
                 and previous.settings == win.settings)
        n = overlap(previous_text, words) if close else 0
        note = suggested = decision = None
        if n and n == len(words) == len(previous_text):
            if win.end - win.start > bridge:
                suggested = "repeat"
                note = "identical consecutive windows: retained as possible repeated speech"
            else:
                suggested = "hold"
                note = "short identical window: treated as a display hold"
            decision = choices.pop(number, None)
            if decision is not None:
                note = f"editor selected {decision}; duration rule suggested {suggested}"
            if (decision or suggested) == "repeat":
                n = 0
        elif number in choices:
            # The row was offered before an earlier edit disambiguated the speakers.
            # Check original, unpropagated speaker marks before accepting that context.
            last_rows = [row for _, row in previous.lines] if previous else []
            if not (close and words and len(last_rows) == len(words)
                    and all(a.matches(b) for a, b in zip(last_rows, words))):
                raise ValueError(f"window {number}: worksheet entry does not match source windows")
            decision = choices.pop(number)
            if decision == "hold":
                raise ValueError(f"window {number}: earlier decisions establish different speakers; "
                                 "set decision to repeat or null, or revise the earlier decision")
            note = "earlier decisions establish different speakers; a full display hold is incompatible"
            if decision == "repeat":
                n = 0
        ids = list(previous_ids[-n:]) if n else []
        for pos, (source_line, content) in enumerate(win.lines):
            if pos >= n:
                ids.append(len(lines) + 1)
                lines.append(dict(id=ids[-1], text=content.display(), observations=[]))
            else:
                words[pos] = previous_text[len(previous_text) - n + pos].with_attribution(content)
                lines[ids[pos] - 1]["text"] = words[pos].display()
            occurrence = lines[ids[pos] - 1]
            occurrence["observations"].append(dict(window=number, source_line=source_line,
                                                  start_ms=win.start, end_ms=win.end))
        if len(ids) > n:
            groups.append(dict(start_ms=win.start, end_ms=win.end, line_ids=ids[n:]))
        elif groups and ids:
            groups[-1]["end_ms"] = win.end
        decisions.append(dict(window=number, cue_id=win.key, start_ms=win.start,
                              end_ms=win.end, carried=n, line_ids=ids, review=note,
                              suggested=suggested, decision=decision))
        previous_text, previous_ids, previous = words, ids, win
    if choices:
        raise ValueError(f"worksheet references non-ambiguous or absent windows: {sorted(choices)}")
    return dict(windows=decisions, lines=lines, cues=groups)


def worksheet(report):
    entries = []
    for win in report["windows"]:
        if win["suggested"] or win["decision"]:
            entries.append(dict(window=win["window"], start_ms=win["start_ms"], end_ms=win["end_ms"],
                                rows=[report["lines"][i-1]["text"] for i in win["line_ids"]],
                                suggested=win["suggested"], decision=win["decision"]))
    basis = [dict(window=win["window"], decision=win["decision"])
             for win in report["windows"] if win["decision"]]
    return dict(format=REVIEW_FORMAT, source_sha256=report["source_sha256"], generated_with=basis,
                bridge_ms=report["bridge_ms"], gap_ms=report["gap_ms"], windows=entries)


def files(report):
    lines = report["lines"]
    transcript = "".join(line["text"] + "\n" for line in lines)
    blocks = []
    for n, cue in enumerate(report["cues"], 1):
        body = "\n".join(html.escape(lines[i-1]["text"], quote=False) for i in cue["line_ids"])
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
    parser.add_argument("-f", "--format", choices=["text", "srt", "audit", "bundle", "review"], default="text")
    parser.add_argument("-o", "--output", type=Path, help="new file (stdout by default)")
    parser.add_argument("--gap-ms", type=int, default=0, help="largest gap across which rows can carry (default 0)")
    parser.add_argument("--bridge-ms", type=int, default=50, help="maximum duration of an identical display hold (default 50)")
    parser.add_argument("--decisions", type=Path, help="apply a source-bound review JSON worksheet")
    parser.add_argument("--require-reviewed", action="store_true", help="exit before export if any ambiguous window has no decision")
    args = parser.parse_args(argv)
    if min(args.gap_ms, args.bridge_ms) < 0:
        parser.error("gap and bridge durations must be nonnegative")
    if args.format == "bundle" and not args.output:
        parser.error("bundle requires -o FILE")
    try:
        sheet = None
        if args.decisions:
            sheet = json.loads(args.decisions.read_text(encoding="utf-8-sig"))
            if sheet is None:
                raise ValueError("expected a review worksheet object")
        report = reconstruct(args.source.read_bytes(), args.gap_ms, args.bridge_ms, sheet)
        review = worksheet(report)
        pending = [w["window"] for w in review["windows"] if w["decision"] is None]
        if args.require_reviewed and pending:
            raise ValueError(f"unresolved review windows: {pending}; fill decision with hold or repeat")
        if args.format == "review":
            data = (json.dumps(review, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        else:
            outputs = files(report)
            names = dict(text="transcript.txt", srt="captions.srt", audit="audit.json")
            data = bundle(outputs) if args.format == "bundle" else outputs[names[args.format]].encode("utf-8")
        if args.output:
            save_new(args.output, data)
        else:
            sys.stdout.buffer.write(data)
        print(f"{len(report['windows'])} snapshot(s), {len(report['lines'])} recovered row(s), "
              f"{len(review['windows'])} review note(s), {len(pending)} unresolved", file=sys.stderr)
    except (OSError, ValueError) as error:
        parser.exit(2, f"rollup: {error}\n")


if __name__ == "__main__":
    main()
