#!/usr/bin/env python3
"""Retiming for UTF-8 SubRip with manually paired timeline anchors."""
import argparse
from bisect import bisect_left
import csv
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import heapq
import json
import os
from pathlib import Path
import re
import sys
import tempfile

STAMP = r"[0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3}"
TIMING = re.compile(rf"[ \t]*(?P<start>{STAMP})[ \t]+-->[ \t]+(?P<end>{STAMP})[ \t]*")
UTF8_BOM = b"\xef\xbb\xbf"


def milliseconds(stamp):
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def timestamp(value, original):
    seconds, ms = divmod(value, 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    width = original.index(":")
    return f"{h:0{width}d}:{m:02}:{s:02},{ms:03}"


@dataclass(frozen=True)
class Cue:
    label: str
    start: int
    end: int
    spans: tuple


def parse(data):
    """Keep the original string and replace only validated timestamp spans."""
    nul = data.find(b"\x00")
    if nul != -1:
        raise ValueError(f"embedded NUL at byte offset {nul} (zero-based)")
    has_bom = data.startswith(UTF8_BOM)
    source = data.removeprefix(UTF8_BOM).decode("utf-8")
    lines = list(re.finditer(r"([^\r\n]*)(?:\r\n|\r|\n|$)", source))
    cues = []
    i = 0
    while i < len(lines):
        line = lines[i][1]
        if not line.strip(" \t"):
            i += 1
            continue
        if not re.fullmatch(r"[ \t]*[0-9]+[ \t]*", line):
            raise ValueError(f"line {i+1}: expected numeric SRT cue index")
        label = line.strip()
        i += 1
        timing = i < len(lines) and TIMING.fullmatch(lines[i][1])
        if not timing:
            raise ValueError(f"line {i+1}: expected HH:MM:SS,mmm --> HH:MM:SS,mmm")
        start, end = map(milliseconds, timing.groups())
        if end <= start:
            raise ValueError(f"line {i+1}: source end must follow start")
        offset = lines[i].start()
        spans = tuple((offset + timing.start(k), offset + timing.end(k)) for k in (1, 2))
        cues.append(Cue(label, start, end, spans))
        i += 1
        first_text = i
        while i < len(lines) and lines[i][1].strip(" \t"):
            if (i + 1 < len(lines) and re.fullmatch(r"[ \t]*[0-9]+[ \t]*", lines[i][1])
                    and TIMING.fullmatch(lines[i+1][1])):
                raise ValueError(f"line {i+1}: ambiguous cue boundary, insert a blank separator")
            i += 1
        if first_text == i:
            raise ValueError(f"cue {label}: expected at least one text line")
    if not cues:
        raise ValueError("no SRT cues found")
    return source, has_bom, cues


class TimeMap:
    def __init__(self, pairs):
        if not pairs:
            raise ValueError("at least one anchor is required")
        self.source, self.target = zip(*pairs)
        for i, (s, t) in enumerate(pairs):
            if min(s, t) < 0:
                raise ValueError(f"anchor {i+1}: use nonnegative milliseconds")
            if i and (s <= self.source[i-1] or t <= self.target[i-1]):
                raise ValueError(f"anchor {i+1}: both columns must strictly increase in file order")

    def point(self, t):
        i = bisect_left(self.source, t)
        if i < len(self.source) and self.source[i] == t:
            exact, region = Fraction(self.target[i]), f"anchor {i+1}"
        elif i == 0 or i == len(self.source):
            j = 0 if i == 0 else -1
            exact = Fraction(t + self.target[j] - self.source[j])
            region = "before first" if i == 0 else "after last"
        else:
            s, u = self.source[i-1:i+1]
            a, b = self.target[i-1:i+1]
            exact = a + Fraction((b-a)*(t-s), u-s)
            region = f"segment {i}"
        # Floor(x + 1/2); ties go to the later millisecond.
        rounded = (2*exact.numerator + exact.denominator) // (2*exact.denominator)
        return {"source_ms": t, "region": region, "exact_ms": str(exact), "target_ms": rounded}


def read_map(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ["source_ms", "target_ms"]:
            raise ValueError("expected CSV header source_ms,target_ms")
        pairs = []
        for row in reader:
            if len(row) != 2 or any(not re.fullmatch("[0-9]+", cell) for cell in row):
                raise ValueError(f"anchor CSV line {reader.line_num}: expected two nonnegative integer milliseconds")
            pairs.append(tuple(map(int, row)))
    return TimeMap(pairs)


def check_landmarks(mapping, landmarks, tolerance):
    anchors = set(mapping.source)
    results = []
    for source, observed in zip(landmarks.source, landmarks.target):
        if source in anchors:
            raise ValueError(f"check at {source} ms duplicates a fitted anchor; use an independent observation")
        prediction = mapping.point(source)
        error = prediction["target_ms"] - observed
        results.append({**prediction, "observed_ms": observed, "error_ms": error})
    worst = max(results, key=lambda row: abs(row["error_ms"]))
    misses = [r["source_ms"] for r in results if tolerance is not None and abs(r["error_ms"]) > tolerance]
    return {"tolerance_ms": tolerance, "max_abs_error_ms": abs(worst["error_ms"]),
            "worst_source_ms": worst["source_ms"], "over_tolerance_source_ms": misses,
            "observations": results}


def inspect(cues, mapping):
    rows, issues = [], []
    times = {}
    for ordinal, cue in enumerate(cues, 1):
        start, end = (mapping.point(t) for t in (cue.start, cue.end))
        rows.append({"cue": ordinal, "srt_index": cue.label, "start": start, "end": end})
        for point in (start, end):
            times.setdefault(point["target_ms"], set()).add(point["source_ms"])
        if start["target_ms"] < 0:
            issues.append({"severity": "error", "kind": "before_zero", "cue": ordinal})
        if start["target_ms"] == end["target_ms"]:
            issues.append({"severity": "error", "kind": "collapsed", "cue": ordinal})
    # Quantization can close a positive gap or collapse distinct starts/ends.
    for target, origins in sorted(times.items()):
        if len(origins) > 1:
            issues.append({"severity": "warning", "kind": "rounded_boundaries_coincide",
                           "target_ms": target, "source_ms": sorted(origins)})

    # All active, nonempty intervals overlap this start. Keep one witness and
    # an exact count to keep diagnostics linear even for nested/simultaneous cues.
    active = []
    for row in sorted(rows, key=lambda r: (r["start"]["target_ms"], r["cue"])):
        start, end = row["start"]["target_ms"], row["end"]["target_ms"]
        if start == end:
            continue
        while active and active[0][0] <= start:
            heapq.heappop(active)
        if active:
            issues.append({"severity": "warning", "kind": "overlap", "cue": row["cue"],
                           "with_cue": active[0][1], "overlapping_prior_count": len(active)})
        heapq.heappush(active, (end, row["cue"]))
    return rows, issues


def fragments(source, cues):
    cursor = 0
    for cue in cues:
        for a, b in cue.spans:
            yield source[cursor:a]
            cursor = b
    yield source[cursor:]


def render(source, bom, cues, rows):
    pieces = []
    gaps = iter(fragments(source, cues))
    for cue, row in zip(cues, rows):
        for (a, b), key in zip(cue.spans, ("start", "end")):
            pieces.extend((next(gaps), timestamp(row[key]["target_ms"], source[a:b])))
    pieces.append(next(gaps))
    return (UTF8_BOM if bom else b"") + "".join(pieces).encode("utf-8")


def publish(output, data, original, bom, cues, rows):
    """Publish an entirely validated, closed file at a previously unused name."""
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".cueloom-", delete=False) as f:
        name = Path(f.name)
    try:
        name.write_bytes(data)
        reopened, found_bom, parsed = parse(name.read_bytes())
        expected = [(r["start"]["target_ms"], r["end"]["target_ms"]) for r in rows]
        if ([(c.start,c.end) for c in parsed] != expected or found_bom != bom or
                list(fragments(original,cues)) != list(fragments(reopened,parsed))):
            raise ValueError("export failed timing or content verification")
        os.link(name, output)
    finally:
        name.unlink(missing_ok=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("subtitle", type=Path)
    cli.add_argument("anchors", type=Path, help="CSV with source_ms,target_ms columns")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="inspect timings and diagnostics without creating files")
    mode.add_argument("--output", type=Path, help="publish a verified SRT to a new path")
    cli.add_argument("--checks", type=Path, help="independently observed source_ms,target_ms CSV for measuring timing error")
    cli.add_argument("--max-error-ms", type=int, help="block export if an independent check exceeds this absolute error")
    args = cli.parse_args()
    if args.max_error_ms is not None and (not args.checks or args.max_error_ms < 0):
        cli.error("--max-error-ms needs --checks and a nonnegative integer tolerance")
    try:
        source_bytes = args.subtitle.read_bytes()
        source, bom, cues = parse(source_bytes)
        mapping = read_map(args.anchors)
        rows, issues = inspect(cues, mapping)
        audit_checks = {}
        if args.checks:
            quality = check_landmarks(mapping, read_map(args.checks), args.max_error_ms)
            audit_checks["landmark_check"] = quality
            if quality["over_tolerance_source_ms"]:
                issues.append({"severity": "error", "kind": "landmark_error",
                               "source_ms": quality["over_tolerance_source_ms"]})
        blocked = any(i["severity"] == "error" for i in issues)
        status = "blocked" if blocked else "ready"
        output_hash = None
        if not blocked and args.output is not None:
            data = render(source, bom, cues, rows)
            publish(args.output, data, source, bom, cues, rows)
            output_hash = hashlib.sha256(data).hexdigest()
            status = "exported"
        print(json.dumps({"schema": "cue-loom/1", "status": status,
                          "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
                          "output_sha256": output_hash,
                          "anchors_ms": list(zip(mapping.source,mapping.target)),
                          "cues": rows, "diagnostics": issues, **audit_checks}, ensure_ascii=False, indent=2))
        return 3 if blocked else 0
    except (ValueError, OSError, csv.Error) as exc:
        print(f"cue-loom: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
