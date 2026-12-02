"""Reconform point cues to a versioned picture edit."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from edl import load_edl
from timecode import CLOCKS


@dataclass(frozen=True)
class Segment:
    name: str
    start: int
    stop: int
    dest: int


def load_table(path, fields):
    raw = path.read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    seen = set()
    rows = []
    try:
        if next(reader, None) != fields:
            raise ValueError(f"{path}: expected header {','.join(fields)}")
        for row in reader:
            line = reader.line_num
            if len(row) != len(fields):
                raise ValueError(f"{path}:{line}: expected {len(fields)} columns")
            if not row[0].strip() or row[0] in seen:
                raise ValueError(f"{path}:{line}: empty or duplicate ID {row[0]!r}")
            seen.add(row[0])
            rows.append((line, row))
    except csv.Error as exc:
        raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
    return rows, hashlib.sha256(raw).hexdigest()


def read_segments(clock, path, reel=None):
    if reel is None:
        rows, digest = load_table(path, ["segment", "source_in", "source_out", "record_in"])
    else:
        rows, digest = load_edl(path, clock, reel)
    segments = []
    end_of_day = "24:00:00" + (";" if clock.drop else ":") + "00"
    for line, (name, src, out, dst) in rows:
        try:
            a, b = clock.parse(src), clock.day if out == end_of_day else clock.parse(out)
            dest = clock.parse(dst)
            if a >= b:
                raise ValueError("empty or reversed source interval")
            if dest + b - a > clock.day:
                raise ValueError("destination extends beyond midnight")
        except ValueError as exc:
            raise ValueError(f"{path}:{line}: {exc}") from exc
        segments.append(Segment(name, a, b, dest))
    previous = None
    for current in sorted(segments, key=lambda s: s.dest):
        if previous and previous.dest + previous.stop - previous.start > current.dest:
            raise ValueError(f"{path}: destination overlap: {previous.name!r}, {current.name!r}")
        previous = current
    return segments, digest


def csv_bytes(header, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def reconform(rate, cue_path, edit_path, reel=None, coverage=False):
    clock = CLOCKS[rate]
    segments, edit_hash = read_segments(clock, edit_path, reel)
    rows, cue_hash = load_table(cue_path, ["cue", "name", "source_tc"])
    cues = []
    for line, (key, name, tc) in rows:
        try:
            frame = clock.parse(tc)
        except ValueError as exc:
            raise ValueError(f"{cue_path}:{line}: {exc}") from exc
        cues.append((frame, key, name, tc))
    # End events precede starts, which precede cue queries: [in, out).
    events = [(s.start, 1, i) for i, s in enumerate(segments)]
    events.extend((s.stop, 0, i) for i, s in enumerate(segments))
    events.extend((cue[0], 2, i) for i, cue in enumerate(cues))
    active = set()
    matches = [[] for _ in cues]
    for _, kind, i in sorted(events):
        if kind == 0:
            active.remove(i)
        elif kind == 1:
            active.add(i)
        else:
            for j in active:
                s = segments[j]
                matches[i].append((s.dest + cues[i][0] - s.start, s.name))
    audit, prompts = [], []
    statuses = Counter()
    for (frame, key, name, tc), hits in zip(cues, matches):
        state = ("deleted" if not hits else "mapped" if len(hits) == 1 else "reused")
        statuses[state] += 1
        if not hits:
            audit.append([key, name, tc, state, "", "", ""])
        for dest, segment in sorted(hits):
            label = clock.format(dest)
            audit.append([key, name, tc, state, segment, label, dest - frame])
            prompts.append((dest, key, segment, name, label))
    sheet = [[key, name, label, segment] for _, key, segment, name, label in sorted(prompts)]
    summary = {
        "schema": 1, "rate": rate, "source_cues": len(cues), "segments": len(segments),
        "record_triggers": len(sheet), "cue_counts": {s: statuses[s] for s in ("mapped", "reused", "deleted")},
        "input_sha256": {"cues": cue_hash, "edits": edit_hash},
    }
    if reel is not None:
        summary["edl_reel"] = reel
    output = {
        "prompts.csv": csv_bytes(["cue", "name", "record_tc", "segment"], sheet),
        "audit.csv": csv_bytes(["cue", "name", "source_tc", "status", "segment", "record_tc", "delta_frames"], audit),
        "summary.json": (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode(),
    }
    if coverage:
        # Count how many destination copies each source frame has, including
        # internal gaps where the cue list may contain no trigger to warn us.
        changes = Counter()
        for segment in segments:
            changes[segment.start] += 1
            changes[segment.stop] -= 1
        spans = []
        copies = 0
        start = None
        for point, delta in sorted(changes.items()):
            if delta == 0:
                continue
            if start is not None:
                spans.append((start, point, copies, (point - start) * copies))
            copies += delta
            start = point
        output["coverage.csv"] = csv_bytes(
            ["source_in_frame", "source_out_frame", "copies", "record_frames"], spans)
    return output


def publish(target, files):
    # Link a complete archive into place; concurrent writers cannot replace it.
    with NamedTemporaryFile(dir=target.parent, prefix=".cue-", delete=False) as temp:
        name = temp.name
    try:
        with ZipFile(name, "w") as z:
            for filename, data in files.items():
                info = ZipInfo(filename)
                info.compress_type = ZIP_DEFLATED
                z.writestr(info, data)
        os.link(name, target)
    finally:
        os.unlink(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rate", choices=CLOCKS, required=True)
    parser.add_argument("cues", type=Path)
    parser.add_argument("edits", type=Path)
    parser.add_argument("output", type=Path, help="new ZIP containing prompts.csv, audit.csv and summary.json")
    parser.add_argument("--edl-reel", help="read cuts-only CMX 3600; match this source reel")
    parser.add_argument("--coverage", action="store_true", help="include source frame coverage by multiplicity")
    args = parser.parse_args()
    try:
        files = reconform(args.rate, args.cues, args.edits, args.edl_reel, args.coverage)
        publish(args.output, files)
    except (OSError, ValueError) as exc:
        print(f"cue-splice: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
