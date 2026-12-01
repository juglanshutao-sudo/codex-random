#!/usr/bin/env python3
"""Retiming of an external SRT against an ordered set of source intervals."""
import argparse
from bisect import bisect_left
import csv
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

SCALE = 10**18  # decimal seconds with up to 18 fractional places
MS = SCALE // 1000
TIME = r"([0-9]{2,9}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
TIMING = re.compile(rf"{TIME}[ \t]+-->[ \t]+{TIME}")


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Cue:
    ordinal: int
    number: str
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Cut:
    line: int
    label: str
    start: int
    end: int


def seconds(value, where):
    value = value.strip()
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,18})?", value):
        raise InputError(f"{where}: expected nonnegative decimal seconds (up to 18 places)")
    whole, _, decimal = value.partition(".")
    return int(whole) * SCALE + int(decimal.ljust(18, "0"))


def decimal_seconds(ticks):
    whole, fraction = divmod(ticks, SCALE)
    return f"{whole}.{fraction:018d}".rstrip("0").rstrip(".")


def time_ticks(fields):
    hours, minutes, second, millis = map(int, fields)
    return (((hours * 60 + minutes) * 60 + second) * 1000 + millis) * MS


def timecode(millis):
    secs, milli = divmod(millis, 1000)
    minutes, sec = divmod(secs, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}:{sec:02d},{milli:03d}"


def parse_srt(text):
    """Preserve all text lines; accept CR/LF and blanks with horizontal whitespace."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cues = []
    i = 0
    while i < len(lines):
        if not lines[i].strip(" \t"):
            i += 1
            continue
        number = lines[i].strip()
        if not re.fullmatch("[0-9]+", number):
            raise InputError(f"SRT line {i+1}: expected numeric cue identifier")
        match = TIMING.fullmatch(lines[i+1].strip()) if i+1 < len(lines) else None
        if not match:
            raise InputError(f"SRT line {i+2}: expected HH:MM:SS,mmm --> HH:MM:SS,mmm")
        start, end = time_ticks(match.groups()[:4]), time_ticks(match.groups()[4:])
        if end <= start:
            raise InputError(f"SRT line {i+2}: cue end must follow start")
        i += 2
        first = i
        while i < len(lines) and lines[i].strip(" \t"):
            if i+1 < len(lines) and lines[i].strip().isdigit() and TIMING.fullmatch(lines[i+1].strip()):
                raise InputError(f"SRT line {i+1}: missing blank line before cue")
            i += 1
        if i == first:
            raise InputError(f"SRT line {i+1}: missing subtitle text")
        cues.append(Cue(len(cues)+1, number, start, end, "\n".join(lines[first:i])))
    return cues


def parse_cuts(text, duration):
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    cuts, markers = [], []
    try:
        for row in rows:
            line = rows.line_num
            if not row:
                continue
            if len(row) != 3:
                raise InputError(f"CSV line {line}: expected 3 fields: start,end,label")
            start = seconds(row[0] or "0", f"CSV line {line} start")
            if duration is not None and start > duration:
                raise InputError(f"CSV line {line}: start exceeds source duration")
            if not row[1].strip():
                markers.append({"csv_line": line, "label": row[2], "source_s": decimal_seconds(start)})
                continue
            end = seconds(row[1], f"CSV line {line} end")
            if end <= start:
                raise InputError(f"CSV line {line}: end must follow start")
            if duration is not None and end > duration:
                raise InputError(f"CSV line {line}: end exceeds source duration")
            cuts.append(Cut(line, row[2], start, end))
    except csv.Error as exc:
        raise InputError(f"CSV line {rows.line_num}: {exc}") from exc
    if not cuts:
        raise InputError("CSV: at least one kept segment is required")
    return cuts, markers


def rounded_ms(ticks):
    return (ticks + MS//2) // MS


def interval(start, end):
    return [decimal_seconds(start), decimal_seconds(end)]


class CueIndex:
    """Start-ordered leaves; each internal node records its latest cue end."""
    def __init__(self, cues):
        self.cues = sorted(cues, key=lambda c: (c.start, c.ordinal))
        self.starts = [cue.start for cue in self.cues]
        self.width = 1 << (max(1, len(cues)) - 1).bit_length()
        self.max_end = [0] * (2*self.width)
        for i, cue in enumerate(self.cues):
            self.max_end[self.width+i] = cue.end
        for node in range(self.width-1, 0, -1):
            self.max_end[node] = max(self.max_end[2*node], self.max_end[2*node+1])

    def intersecting(self, start, end):
        stop = bisect_left(self.starts, end)

        def walk(node, lo, hi):
            if lo >= stop or self.max_end[node] <= start:
                return
            if hi-lo == 1:
                yield self.cues[lo]
                return
            middle = (lo+hi)//2
            yield from walk(node*2, lo, middle)
            yield from walk(node*2+1, middle, hi)
        return walk(1, 0, self.width)


def conform(cues, cuts, markers):
    index = CueIndex(cues)
    records, collapsed, segments, blocks = [], [], [], []
    used = set()
    offset = 0
    for segment, cut in enumerate(cuts, 1):
        segment_end = offset + cut.end - cut.start
        segments.append({"segment": segment, "csv_line": cut.line, "label": cut.label,
                         "source_s": interval(cut.start, cut.end),
                         "timeline_s": interval(offset, segment_end)})
        for cue in index.intersecting(cut.start, cut.end):
            lo, hi = max(cue.start, cut.start), min(cue.end, cut.end)
            left, right = offset + lo - cut.start, offset + hi - cut.start
            start_ms, end_ms = rounded_ms(left), rounded_ms(right)
            record = {"source_ordinal": cue.ordinal, "source_id": cue.number, "segment": segment,
                      "source_cue_s": interval(cue.start, cue.end), "kept_source_s": interval(lo, hi),
                      "timeline_s": interval(left, right), "srt_ms": [start_ms, end_ms],
                      "clipped": lo != cue.start or hi != cue.end}
            if start_ms == end_ms:
                collapsed.append(record)
                continue
            used.add(cue.ordinal)
            number = len(blocks) + 1
            records.append({"output_id": number, **record})
            blocks.append(f"{number}\n{timecode(start_ms)} --> {timecode(end_ms)}\n{cue.text}\n\n")
        offset = segment_end
    report = {"schema": "caption-splice/1", "units": "decimal seconds; srt_ms in integer milliseconds",
              "duration_s": decimal_seconds(offset), "source_cue_count": len(cues), "segments": segments,
              "markers_skipped": markers, "cues": records, "collapsed": collapsed,
              "source_ordinals_without_output": [cue.ordinal for cue in cues if cue.ordinal not in used]}
    return "".join(blocks), report


def digest(data):
    return hashlib.sha256(data).hexdigest()


def publish(destination, srt, report):
    if os.path.lexists(destination):
        raise InputError(f"destination already exists: {destination}; choose a new directory")
    with tempfile.TemporaryDirectory(prefix=".caption-splice-", dir=destination.parent) as staging:
        bundle = Path(staging) / "result"
        bundle.mkdir()
        (bundle / "edited.srt").write_bytes(srt)
        (bundle / "provenance.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n",
                                               encoding="utf-8")
        bundle.rename(destination)


def locate(cues, cuts, report, timestamp):
    """Distinguish the exact edit at an instant from cues visible after SRT rounding."""
    if timestamp >= sum(cut.end-cut.start for cut in cuts):
        raise InputError("--at is outside the edited timeline (the end is exclusive)")
    offset = 0
    for number, cut in enumerate(cuts, 1):
        stop = offset+cut.end-cut.start
        if timestamp < stop:
            break
        offset = stop
    visible = []
    for record in report["cues"]:
        start_ms, end_ms = record["srt_ms"]
        if start_ms*MS <= timestamp < end_ms*MS:
            cue = cues[record["source_ordinal"]-1]
            visible.append({"output_id": record["output_id"], "source_ordinal": cue.ordinal,
                            "source_id": cue.number, "segment": record["segment"],
                            "clipped": record["clipped"], "text": cue.text})
    return {"timeline_s": decimal_seconds(timestamp), "segment": number, "csv_line": cut.line,
            "label": cut.label, "source_s": decimal_seconds(cut.start+timestamp-offset),
            "visible_srt_cues": visible}


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("check", "validate inputs and preview the result"),
                            ("locate", "find the source instant and visible captions at an edited time"),
                            ("export", "write edited.srt and provenance.json together")]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("srt", type=Path, help="source subtitle file")
        cmd.add_argument("edits", type=Path, help="ordered, headerless start,end,label CSV (seconds)")
        cmd.add_argument("--duration", help="source media duration in decimal seconds")
        cmd.add_argument("--encoding", default="utf-8-sig", help="source SRT encoding, default UTF-8 (BOM accepted)")
        if name == "locate":
            cmd.add_argument("--at", required=True, help="instant on the edited timeline in decimal seconds")
        if name == "export":
            cmd.add_argument("directory", type=Path, help="new destination inside an existing directory")
    args = parser.parse_args(argv)
    try:
        duration = seconds(args.duration, "--duration") if args.duration is not None else None
        srt_bytes, csv_bytes = args.srt.read_bytes(), args.edits.read_bytes()
        cues = parse_srt(srt_bytes.decode(args.encoding))
        cuts, markers = parse_cuts(csv_bytes.decode("utf-8-sig"), duration)
        if duration is not None:
            for cue in cues:
                if cue.end > duration:
                    raise InputError(f"SRT cue {cue.ordinal}: end exceeds source duration")
        srt, report = conform(cues, cuts, markers)
        if args.command == "locate":
            position = locate(cues, cuts, report, seconds(args.at, "--at"))
            print(json.dumps(position, ensure_ascii=False, indent=2))
            return 0
        encoded = srt.encode("utf-8")
        report["inputs"] = {"srt": {"name": args.srt.name, "sha256": digest(srt_bytes), "encoding": args.encoding},
                            "csv": {"name": args.edits.name, "sha256": digest(csv_bytes)}}
        report["output_sha256"] = digest(encoded)
        if args.command == "export":
            publish(args.directory, encoded, report)
        print(f"{len(cuts)} segments | {report['duration_s']} s | {len(report['cues'])} output cues | "
              f"{sum(c['clipped'] for c in report['cues'])} clipped | {len(report['collapsed'])} sub-ms lost | "
              f"{len(markers)} markers skipped")
    except (InputError, OSError, UnicodeError, LookupError) as exc:
        print(f"caption-splice: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
