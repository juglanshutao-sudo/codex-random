#!/usr/bin/env python3
"""Retime WebVTT timing tokens using a table of cut-to-cut landmarks."""
import argparse
from bisect import bisect_left, bisect_right
import csv
from dataclasses import dataclass
from fractions import Fraction
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


class Problem(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


STAMP = r"(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
TIMING = re.compile(rf"^([ \t]*)({STAMP})([ \t]+-->[ \t]+)({STAMP})([ \t].*|)$")
TAG = re.compile(r"<([^>]*)(>|$)")
HEADER = re.compile(r"^\ufeff?WEBVTT(?:[ \t].*)?$")


def millis(stamp):
    result = 0
    for part in stamp[:-4].split(":"):
        result = 60 * result + int(part)
    return result * 1000 + int(stamp[-3:])


def format_like(value, template):
    seconds, ms = divmod(value, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    short = f"{minutes:02}:{seconds:02}.{ms:03}"
    if template.count(":") == 2 or hours:
        width = len(template.split(":", 1)[0]) if template.count(":") == 2 else 2
        return f"{hours:0{width}d}:{short}"
    return short


def read_anchors(data):
    reader = csv.reader(io.StringIO(data, newline=""), strict=True)
    if next(reader, None) != ["source_ms", "target_ms"]:
        raise Problem("anchor_header", "expected CSV header source_ms,target_ms")
    anchors = []
    for row in reader:
        if not row:
            continue
        if len(row) != 2 or any(re.fullmatch(r"[0-9]+", cell) is None for cell in row):
            raise Problem("anchor_value", f"anchors line {reader.line_num}: enter two unsigned integer milliseconds")
        source, target = map(int, row)
        if anchors and (source <= anchors[-1][0] or target <= anchors[-1][1]):
            raise Problem("anchor_order", f"anchors line {reader.line_num}: both clocks must strictly increase; check the previous landmark")
        anchors.append((source, target))
    if len(anchors) < 2:
        raise Problem("anchor_count", "supply at least two distinct corresponding landmarks")
    return anchors


@dataclass
class Band:
    name: str
    left: tuple
    right: tuple
    slope: Fraction
    marks: int = 0
    spans: int = 0

    def as_dict(self):
        return dict(band=self.name, source_interval_ms=[None if self.name == "before" else self.left[0],
                                               None if self.name == "after" else self.right[0]],
                    target_interval_ms=[None if self.name == "before" else self.left[1],
                                               None if self.name == "after" else self.right[1]],
                    slope=str(self.slope), marks=self.marks, cue_spans=self.spans)


class Warp:
    def __init__(self, anchors, policy):
        self.sources = [p[0] for p in anchors]
        self.anchors = anchors
        self.policy = policy
        self.bands = []
        for i, (a, b) in enumerate(zip(anchors, anchors[1:])):
            slope = Fraction(b[1] - a[1], b[0] - a[0])
            self.bands.append(Band(str(i + 1), a, b, slope))
        self.bands.insert(0, Band("before", anchors[0], anchors[0],
                                  self.bands[0].slope if policy == "extend" else Fraction(1)))
        self.bands.append(Band("after", anchors[-1], anchors[-1],
                               self.bands[-1].slope if policy == "extend" else Fraction(1)))
        self.span_deltas = [0] * (len(self.bands) + 1)
        self.seen_target = {}

    def locate(self, t):
        if t == self.sources[-1]:
            return len(self.anchors) - 1
        return bisect_right(self.sources, t)

    def predict(self, old, where):
        index = self.locate(old)
        band = self.bands[index]
        if band.name in ("before", "after") and self.policy == "reject":
            raise Problem("outside", f"{where}: {old} ms is {band.name} anchor coverage; add a landmark or select --outside offset/extend")
        numerator = band.left[1] * band.slope.denominator + (old - band.left[0]) * band.slope.numerator
        if numerator < 0:
            raise Problem("negative", f"{where}: {old} ms maps before zero; revise the first landmark or outside policy")
        # Round exact nonnegative ratios to nearest millisecond, ties up.
        new = (2 * numerator + band.slope.denominator) // (2 * band.slope.denominator)
        return new, band

    def mark(self, stamp, where):
        old = millis(stamp)
        new, band = self.predict(old, where)
        previous = self.seen_target.get(new)
        if previous and previous[0] != old:
            raise Problem("collision", f"{where}: {old} ms and {previous[0]} ms ({previous[1]}) both round to {new} ms; revise nearby anchors")
        self.seen_target.setdefault(new, (old, where))
        band.marks += 1
        return old, new

    def span(self, start, end):
        # Positive-length intersection with each open band. A cue ending
        # exactly at an anchor belongs only to the band on its left.
        first = bisect_right(self.sources, start)
        last = bisect_left(self.sources, end)
        self.span_deltas[first] += 1
        self.span_deltas[last + 1] -= 1
        return first, last

    def report(self):
        count = 0
        for band, delta in zip(self.bands, self.span_deltas):
            count += delta
            band.spans = count
        return [b.as_dict() for b in self.bands]


class Lines:
    """Change line content while retaining each original CRLF, CR or LF."""
    def __init__(self, data):
        self.parts = re.split(r"(\r\n|\r|\n)", data)
        self.count = (len(self.parts) + 1) // 2

    def __getitem__(self, i):
        return self.parts[2 * i]

    def __setitem__(self, i, value):
        self.parts[2 * i] = value

    def blocks(self, start):
        i = start
        while i < self.count:
            if self[i] == "":
                i += 1
                continue
            begin = i
            while i < self.count and self[i] != "":
                i += 1
            yield begin, i


def retime(data, anchors, outside="reject", details=False):
    lines = Lines(data)
    if "\0" in data or not HEADER.fullmatch(lines[0]) or "-->" in lines[0]:
        raise Problem("signature", "expected UTF-8 WebVTT with a WEBVTT signature and no NUL")
    i = 1
    while i < lines.count and lines[i]:
        if lines[i].lstrip().upper().startswith("X-TIMESTAMP-MAP"):
            raise Problem("hls_map", f"line {i+1}: HLS local/MPEGTS mapping requires an explicit playlist timeline")
        if "-->" in lines[i]:
            raise Problem("header_separator", f"line {i+1}: add a blank line between the header and the first cue")
        i += 1
    warp = Warp(anchors, outside)
    report = dict(cues=0, inline_marks=0, overlap_starts=0, crossing_cues=0,
                  outside=outside, anchors=len(anchors))
    if details:
        report["cue_timings"] = []
    previous_start = max_end = -1
    for begin, end in lines.blocks(i):
        head = lines[begin]
        # An identifier can itself look like a directive. A timing on the
        # second line distinguishes such cues from a declaration/comment.
        is_note = re.match(r"NOTE(?:$|[ \t])", head) is not None
        declaration = head.rstrip(" \t") in ("STYLE", "REGION")
        cue_follows = begin + 1 < end and "-->" in lines[begin+1]
        if (is_note or declaration) and not cue_follows:
            for j in range(begin, end):
                if "-->" in lines[j]:
                    raise Problem("block_arrow", f"line {j+1}: unexpected --> in a comment or declaration; check for a missing blank line")
            if declaration and report["cues"]:
                raise Problem("late_block", f"line {begin+1}: move {head.strip()} declarations before the first cue")
            continue
        timed = begin if "-->" in head else begin + 1
        match = TIMING.fullmatch(lines[timed]) if timed < end else None
        if not match or "-->" in match[5]:
            raise Problem("timing_line", f"line {min(timed+1, end)}: expected mm:ss.mmm --> mm:ss.mmm, or hours on either timestamp")
        where = f"cue {report['cues']+1}, line {timed+1}"
        start, finish = millis(match[2]), millis(match[4])
        if start < previous_start or finish <= start:
            raise Problem("cue_order", f"{where}: starts must be nondecreasing and end must follow start")
        if start < max_end:
            report["overlap_starts"] += 1
        previous_start, max_end = start, max(max_end, finish)
        _, new_start = warp.mark(match[2], where + " start")
        _, new_end = warp.mark(match[4], where + " end")
        lines[timed] = "".join((match[1], format_like(new_start, match[2]), match[3],
                                format_like(new_end, match[4]), match[5]))
        previous = start
        inline = []
        for j in range(timed+1, end):
            if "-->" in lines[j]:
                raise Problem("payload_arrow", f"line {j+1}: unexpected --> in cue text; check for a missing blank line")
            def replace_tag(m):
                nonlocal previous
                value = m[1]
                if not value or value[0] not in "0123456789":
                    return m[0]
                if not m[2] or not re.fullmatch(STAMP, value):
                    raise Problem("inline_syntax", f"line {j+1}: invalid inline timestamp {m[0]}")
                old = millis(value)
                if not previous < old < finish:
                    raise Problem("inline_order", f"line {j+1}: {value} must follow the preceding timestamp and precede cue end")
                _, new = warp.mark(value, f"line {j+1} inline")
                previous = old
                report["inline_marks"] += 1
                if details:
                    inline.append([old, new])
                return "<" + format_like(new, value) + ">"
            lines[j] = TAG.sub(replace_tag, lines[j])
        first, last = warp.span(start, finish)
        report["crossing_cues"] += first != last
        if details:
            report["cue_timings"].append(dict(line=timed+1, id=head if timed != begin else None,
                source_ms=[start, finish], target_ms=[new_start, new_end], inline_ms=inline,
                first_band=warp.bands[first].name, last_band=warp.bands[last].name))
        report["cues"] += 1
    report["bands"] = warp.report()
    return "".join(lines.parts), report


def output_info(path, protected):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        raise Problem("output_symlink", f"{path}: choose a regular output file")
    if not stat.S_ISREG(info.st_mode):
        raise Problem("output_type", f"{path}: only regular files can be replaced")
    if any(os.path.samestat(info, item.stat()) for item in protected):
        raise Problem("output_alias", "choose an output distinct from all inputs")
    return info


def publish(path, content, replace, protected):
    previous = output_info(path, protected)
    if previous is not None and not replace:
        raise Problem("output_exists", f"{path} already exists; choose a fresh file or use --replace")
    fd, temporary = tempfile.mkstemp(prefix=".anchor-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
            f.flush()
            if previous is not None:
                os.fchmod(f.fileno(), previous.st_mode & 0o777)
            os.fsync(f.fileno())
        if previous is None:
            try:
                os.link(temporary, path)
            except FileExistsError as exc:
                raise Problem("output_exists", f"{path} appeared during publication; inspect and retry") from exc
        else:
            current = output_info(path, protected)
            if current is None or not os.path.samestat(previous, current) or current.st_ctime_ns != previous.st_ctime_ns:
                raise Problem("output_changed", f"{path} changed during retiming; inspect and retry")
            os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def heldout_report(data, anchors, policy, tolerance):
    reader = csv.reader(io.StringIO(data, newline=""), strict=True)
    if next(reader, None) != ["source_ms", "observed_ms", "label"]:
        raise Problem("observation_header", "expected CSV header source_ms,observed_ms,label")
    warp = Warp(anchors, policy)
    fitted = set(warp.sources)
    seen = set()
    rows = []
    for row in reader:
        if not row:
            continue
        where = f"observations line {reader.line_num}"
        if len(row) != 3 or any(re.fullmatch(r"[0-9]+", v) is None for v in row[:2]):
            raise Problem("observation_value", f"{where}: expected two unsigned integer milliseconds and a label")
        source, observed = map(int, row[:2])
        if source in fitted:
            raise Problem("observation_fitted", f"{where}: {source} ms is a fitted landmark; use an independent observation")
        if source in seen:
            raise Problem("observation_duplicate", f"{where}: {source} ms was already observed; choose a distinct event")
        seen.add(source)
        predicted, band = warp.predict(source, where)
        rows.append(dict(label=row[2], source_ms=source, observed_ms=observed,
                         predicted_ms=predicted, residual_ms=predicted-observed, band=band.name))
    if not rows:
        raise Problem("observation_count", "supply at least one independent observation")
    signed = sorted(row["residual_ms"] for row in rows)
    absolute = sorted(abs(value) for value in signed)
    count = len(rows)
    middle = (count - 1) // 2
    over = None if tolerance is None else sum(value > tolerance for value in absolute)
    return dict(count=count, median_residual_ms=signed[middle], median_absolute_ms=absolute[middle],
                p95_absolute_ms=absolute[(95*count + 99)//100 - 1], max_absolute_ms=absolute[-1],
                max_error_ms=tolerance, over_tolerance=over, passed=None if over is None else over == 0,
                rows=rows)


def display(report):
    print(f"{report['mode']}  {report['cues']} cues, {report['inline_marks']} inline timestamps")
    print(f"{report['crossing_cues']} cues cross landmarks, {report['overlap_starts']} start during an earlier cue")
    print("band       slope      marks   cue spans")
    for b in report["bands"]:
        print(f"{b['band']:<10} {b['slope']:<10} {b['marks']:>5} {b['cue_spans']:>11}")
    for cue in report.get("cue_timings", []):
        print(f"line {cue['line']} {cue['id'] or '(anonymous)'}  {cue['source_ms']} -> {cue['target_ms']} ms, inline {cue['inline_ms']}")

    audit = report.get("observations")
    if audit:
        print(f"Held-out timing: {audit['count']} observations, median absolute error {audit['median_absolute_ms']} ms, worst {audit['max_absolute_ms']} ms")
        for row in audit["rows"]:
            print(f"  {row['label']!r}: source {row['source_ms']} ms, observed {row['observed_ms']} ms, predicted {row['predicted_ms']} ms ({row['residual_ms']:+d} ms)")
        if audit["passed"] is not None:
            print(f"  {audit['over_tolerance']} over the {audit['max_error_ms']} ms limit")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Start with check, then apply the same arguments to write a new file.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in [("check", "dry-run all validation and print the timing report"),
                              ("apply", "write the verified subtitle and print the timing report")]:
        p = commands.add_parser(name, help=description, description=description)
        p.add_argument("vtt", type=Path, help="source UTF-8 WebVTT")
        p.add_argument("anchors", type=Path, help="UTF-8 CSV with columns source_ms,target_ms")
        if name == "apply":
            p.add_argument("output", type=Path, help="destination WebVTT file")
            p.add_argument("--replace", action="store_true", help="atomically replace an existing output")
        p.add_argument("--outside", choices=["reject", "offset", "extend"], default="reject",
                       help="reject beyond landmarks (default), carry nearest offset, or extend nearest slope")
        p.add_argument("--observations", type=Path, help="held-out CSV with source_ms,observed_ms,label")
        p.add_argument("--max-error-ms", type=int, help="withhold release if any observation exceeds this absolute error")
        p.add_argument("--json", action="store_true", help="print a machine-readable report")
        p.add_argument("--details", action="store_true", help="include per-cue IDs, ranges and old/new inline timestamps")
    args = parser.parse_args(argv)
    try:
        if args.max_error_ms is not None and (args.observations is None or args.max_error_ms < 0):
            raise Problem("observation_tolerance", "--max-error-ms requires --observations and a nonnegative limit")
        anchors = read_anchors(args.anchors.read_bytes().decode("utf-8-sig"))
        data = args.vtt.read_bytes().decode("utf-8")
        rendered, report = retime(data, anchors, args.outside, args.details)
        withheld = False
        protected = [args.vtt, args.anchors]
        if args.observations is not None:
            data = args.observations.read_bytes().decode("utf-8-sig")
            audit = heldout_report(data, anchors, args.outside, args.max_error_ms)
            report["observations"] = audit
            withheld = audit["passed"] is False
            protected.append(args.observations)
        if args.command == "apply" and not withheld:
            publish(args.output, rendered.encode("utf-8"), args.replace, protected)
        report["mode"] = args.command
        if args.json:
            print(json.dumps(report, ensure_ascii=True, indent=2))
        else:
            display(report)
        if withheld:
            message = "held-out observations exceeded the requested tolerance; no subtitle was written"
            print(json.dumps(dict(error="timing_accuracy", message=message)) if args.json else message, file=sys.stderr)
            return 3
        return 0
    except (ValueError, csv.Error, OSError) as exc:
        code = getattr(exc, "code", "io" if isinstance(exc, OSError) else "input")
        if args.json:
            print(json.dumps(dict(error=code, message=str(exc))), file=sys.stderr)
        else:
            print(f"error [{code}] {exc}", file=sys.stderr)
        return 1 if isinstance(exc, OSError) else 2


if __name__ == "__main__":
    raise SystemExit(main())
