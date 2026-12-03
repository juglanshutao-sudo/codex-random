"""Calculate CMX video pulls. Run python3 -B pull.py --help for usage."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import tempfile

from handoff import seal
from spans import union
from timecode import RATES, format_tc, parse


@dataclass(frozen=True)
class Edit:
    line: int
    number: str
    reel: str
    start: int
    end: int
    record: int
    record_end: int


def interval(start, end):
    if end <= start:
        raise ValueError("out must follow in on the same day (zero length, reverse or midnight wrap)")
    return start, end


def inventory(path, rate):
    reels = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, []) != ["reel", "start", "end"]:
            raise ValueError("inventory header must be reel,start,end")
        for row in reader:
            if not row:
                continue
            try:
                reel, start, end = [s.strip() for s in row]
                if not reel or reel in reels:
                    raise ValueError("empty or duplicate reel ID")
                reels[reel] = interval(parse(start, rate), parse(end, rate))
            except ValueError as exc:
                raise ValueError(f"inventory line {reader.line_num}: {exc}") from exc
    if not reels:
        raise ValueError("inventory contains no reels")
    return reels


def notice(level, code, line, event, reel, detail):
    return dict(level=level, code=code, line=line, event=event, reel=reel, detail=detail)


def read_edl(path, rate):
    edits, issues = {}, []
    parent_line, parent_number, parent_reel = None, "", ""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for line, raw in enumerate(lines, 1):
        body = raw.strip()
        if not body:
            continue
        freeze = re.fullmatch(r"(?:\*\s*)+FREEZE\s+FRAME", body, re.IGNORECASE)
        if body.startswith("*") and not freeze:
            continue
        if body.upper().startswith("TITLE:"):
            parent_line, parent_number, parent_reel = None, "", ""
            continue
        if body.upper().startswith("FCM:"):
            mode = "DROP FRAME" if rate == "29.97df" else "NON-DROP FRAME"
            if body.partition(":")[2].strip().upper() != mode:
                raise ValueError(f"EDL line {line}: FCM conflicts with --rate {rate}")
            continue
        parts = body.split()
        if freeze or parts[0].upper() == "M2":
            # Multiple annotations may refer to the same physical event row.
            # Retain its identity even after removing its straight-cut mapping.
            edits.pop(parent_line, None)
            code = "FREEZE_FRAME" if freeze else "MOTION"
            location = f"event line {parent_line}" if parent_line else "no preceding event"
            issues.append(notice("error", code, line, parent_number, parent_reel,
                                 f"unsupported timing effect ({location}): {body}"))
            continue
        number = parts[0]
        reel = parts[1] if len(parts) > 1 else ""
        if re.fullmatch(r"[0-9]+", number):
            parent_line, parent_number, parent_reel = line, number, reel
        else:
            parent_line, parent_number, parent_reel = None, "", ""
        try:
            if not re.fullmatch(r"[0-9]+", number):
                raise ValueError("unsupported EDL directive")
            if len(parts) < 4 or parts[2:4] != ["V", "C"]:
                raise ValueError("only single video track V and cut C are supported")
            if len(parts) != 8:
                raise ValueError("expected event, reel, track, cut and four timecodes")
            start, end, record, record_end = (parse(tc, rate) for tc in parts[4:])
            interval(start, end)
            interval(record, record_end)
            if end - start != record_end - record:
                raise ValueError("unequal source and record durations")
            edits[line] = Edit(line, number, reel, start, end, record, record_end)
        except ValueError as exc:
            issues.append(notice("error", "UNSUPPORTED_ROW", line, number, reel, f"{exc}: {body}"))
    if not edits and not issues:
        issues.append(notice("error", "EMPTY_EDL", "", "", "", "no video events"))
    return list(edits.values()), issues


def overlap(a, b, low, high):
    return max(0, min(b, high) - max(a, low))


def record_conflicts(edits):
    """Find one overlapping witness for each event, including nested intervals."""
    witness = {}
    furthest = None
    for edit in sorted(edits, key=lambda e: (e.record, e.line)):
        # If a preceding cut overlaps here, the cut with the furthest end does.
        # All remaining overlapping predecessors already intersect that cut.
        if furthest is not None and edit.record < furthest.record_end:
            witness.setdefault(furthest.line, edit)
            witness[edit.line] = furthest
        if furthest is None or edit.record_end > furthest.record_end:
            furthest = edit
    return witness


def calculate(edits, reels, before, after, rate, issues):
    requests = defaultdict(list)
    mappings = []
    associations = []
    conflicts = record_conflicts(edits)
    for edit in edits:
        a, b = edit.start, edit.end
        row = dict(line=edit.line, event=edit.number, reel=edit.reel,
                   src_in_tc=format_tc(a, rate), src_out_tc=format_tc(b, rate),
                   rec_in_tc=format_tc(edit.record, rate), rec_out_tc=format_tc(edit.record_end, rate))
        mappings.append(row)
        def report(level, code, detail):
            issues.append(notice(level, code, edit.line, edit.number, edit.reel, detail))

        other = conflicts.get(edit.line)
        row["track_status"] = "clear" if other is None else "conflict"
        if other is not None:
            begin = max(edit.record, other.record)
            end = min(edit.record_end, other.record_end)
            report("error", "RECORD_OVERLAP",
                   f"record overlaps event {other.number} line {other.line} on "
                   f"[{format_tc(begin, rate)}, {format_tc(end, rate)}), {end-begin} frames")

        if edit.reel not in reels:
            row["status"] = "unknown_reel"
            report("error", "UNKNOWN_REEL", "no inventory range for this reel")
            continue
        low, high = reels[edit.reel]
        missing_head = before - overlap(a - before, a, low, high)
        missing_tail = after - overlap(b, b + after, low, high)
        missing_front = max(0, min(b, low) - a)
        missing_back = max(0, b - max(a, high))
        available = b - a - missing_front - missing_back
        row.update(pre_missing=missing_head, post_missing=missing_tail,
                   content_head_missing=missing_front, content_tail_missing=missing_back,
                   covered_frames=available)
        if missing_head or missing_tail:
            report("warning", "HANDLE_SHORT", f"missing pre={missing_head} post={missing_tail}")
        if available < b - a:
            report("error", "CONTENT_SHORT", f"missing source head={missing_front} tail={missing_back}")
        row["status"] = "full" if available == b - a else ("partial" if available else "missing")
        lo, hi = max(low, a - before), min(high, b + after)
        if lo < hi:
            requests[edit.reel].append((lo, hi))
            associations.append((edit, row, lo, max(low, a), min(high, b)))
    pulls, by_reel = [], {}
    for reel in sorted(requests):
        starts, parts = [], []
        for start, end in union(requests[reel]):
            number = f"P{len(pulls) + 1:05d}"
            starts.append(start)
            parts.append((number, start))
            pulls.append(dict(pull_id=number, reel=reel, in_tc=format_tc(start, rate),
                              out_tc=format_tc(end, rate), in_frame=start, out_frame=end, frames=end-start))
        by_reel[reel] = starts, parts
    for edit, row, request_start, cut_start, cut_end in associations:
        starts, parts = by_reel[edit.reel]
        pull_id, origin = parts[bisect_right(starts, request_start) - 1]
        row["pull_id"] = pull_id
        if cut_start < cut_end:
            row.update(offset_in=cut_start-origin, offset_out=cut_end-origin,
                       covered_rec_in_tc=format_tc(edit.record + cut_start-edit.start, rate),
                       covered_rec_out_tc=format_tc(edit.record + cut_end-edit.start, rate))
    requested = sum(end - start for group in requests.values() for start, end in group)
    copied = sum(row["frames"] for row in pulls)
    return pulls, mappings, dict(requested_available_frames=requested, pull_frames=copied,
                                 saved_frames=requested-copied, pulls=len(pulls), mapped_rows=len(mappings),
                                 conflicting_events=len(conflicts))


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, columns.split(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Plan minimum CMX source-reel pulls in integer frames.")
    parser.add_argument("edl", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--rate", choices=RATES, required=True)
    parser.add_argument("--before", type=int, default=0, metavar="FRAMES")
    parser.add_argument("--after", type=int, default=0, metavar="FRAMES")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    if min(args.before, args.after) < 0:
        parser.error("handles must be nonnegative")
    destination = args.out
    try:
        if destination.exists() or destination.is_symlink():
            raise ValueError("output directory already exists; choose a new path")
        reels = inventory(args.inventory, args.rate)
        edits, issues = read_edl(args.edl, args.rate)
        pulls, mappings, stats = calculate(edits, reels, args.before, args.after, args.rate, issues)
        errors = sum(d["level"] == "error" for d in issues)
        stats.update(status="incomplete" if errors else "ready", errors=errors,
                     warnings=len(issues)-errors, rate=args.rate, pre_frames=args.before, post_frames=args.after)
        with tempfile.TemporaryDirectory(prefix=".reelpulls-", dir=destination.parent) as temp:
            bundle = Path(temp) / "report"
            bundle.mkdir()
            write_csv(bundle / "pulls.csv", "pull_id reel in_tc out_tc in_frame out_frame frames", pulls)
            write_csv(bundle / "recut.csv", "line event reel status track_status src_in_tc src_out_tc rec_in_tc rec_out_tc "
                      "pull_id offset_in offset_out covered_rec_in_tc covered_rec_out_tc covered_frames "
                      "pre_missing post_missing content_head_missing content_tail_missing", mappings)
            write_csv(bundle / "diagnostics.csv", "level code line event reel detail", issues)
            (bundle / "summary.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
            seal(bundle)
            bundle.rename(destination)
        print(f"{stats['status']}: {len(pulls)} pulls / {stats['pull_frames']} frames; "
              f"saved {stats['saved_frames']}; warnings={stats['warnings']} errors={errors}")
        return 1 if errors else 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"reelpulls: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
