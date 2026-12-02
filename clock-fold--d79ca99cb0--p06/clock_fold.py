#!/usr/bin/env python3
"""Audit local Org CLOCK records using IANA timezone data."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

METRICS = ("worked", "logged", "exclusive", "contested", "excess")
CLOCK = re.compile(r"CLOCK:\s*\[([^\]]+)\](?:\s*--\s*\[([^\]]+)\](?:\s*=>\s*(\d+):([0-5]\d))?)?", re.I)
STAMP = re.compile(r"(\d{4}-\d{2}-\d{2})\s+(?:[^\d\s]+\s+)?(\d{1,2}:\d{2})")
LITERAL = re.compile(r"#\+BEGIN_(SRC|EXAMPLE|EXPORT|COMMENT)\b", re.I)


class StampError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def instant(stamp, zone, fold):
    match = STAMP.fullmatch(stamp.strip())
    if not match:
        raise StampError("invalid-time", f"Expected a date and clock time in [{stamp}].")
    try:
        wall = datetime.strptime(" ".join(match.groups()), "%Y-%m-%d %H:%M")
        candidates = set()
        for occurrence in (0, 1):
            utc = wall.replace(tzinfo=zone, fold=occurrence).astimezone(timezone.utc)
            if utc.astimezone(zone).replace(tzinfo=None) == wall:
                candidates.add(int(utc.timestamp()))
    except (ValueError, OverflowError) as exc:
        raise StampError("invalid-time", f"Invalid date or time in [{stamp}].") from exc
    if not candidates:
        raise StampError("nonexistent", f"[{stamp}] falls in a skipped local time.")
    ambiguous = len(candidates) > 1
    if ambiguous and fold == "reject":
        raise StampError("ambiguous", f"[{stamp}] occurs twice. Verify the intended time.")
    return (max(candidates) if fold == "later" else min(candidates)), ambiguous


def read_clocks(source, zone, fold):
    entries, diagnostics, headings = {}, [], []
    block, comment_depth = None, None
    for line, raw in enumerate(source.splitlines(), 1):
        stripped = raw.strip()
        if block:
            if stripped.upper() == "#+END_" + block:
                block = None
            continue
        begin = LITERAL.match(stripped)
        if begin:
            block = begin[1].upper()
            continue
        heading = re.match(r"^(\*+)\s+(.*)$", raw)
        if heading:
            depth, title = len(heading[1]), heading[2].strip()
            if comment_depth is not None and depth <= comment_depth:
                comment_depth = None
            if comment_depth is None and re.match(r"(?:(?:TODO|DONE)\s+)?COMMENT(?:\s|$)", title):
                comment_depth = depth
            while headings and headings[-1][0] >= depth:
                headings.pop()
            headings.append((depth, title))
            continue
        if comment_depth is not None or not stripped.upper().startswith("CLOCK:"):
            continue
        path = [title for _, title in headings]
        def flag(code, message):
            diagnostics.append(dict(line=line, path=path, code=code, message=message))
        match = CLOCK.fullmatch(stripped)
        if not match:
            flag("syntax", "Expected CLOCK: [start]--[end] with optional => H:MM.")
            continue
        start, end, hours, mins = match.groups()
        if end is None:
            flag("open", "Clock has no end. Close it in Org to include it.")
            continue
        try:
            lo, repeated_start = instant(start, zone, fold)
            hi, repeated_end = instant(end, zone, fold)
        except StampError as error:
            flag(error.code, str(error))
            continue
        if hi <= lo:
            flag("nonpositive", "Clock ends at or before its start in absolute time.")
            continue
        if repeated_start or repeated_end:
            flag("fold-resolved", f"Used the {fold} occurrence of the repeated local time.")
        if hours is not None and (int(hours) * 60 + int(mins)) * 60 != hi - lo:
            flag("duration-mismatch", f"Org annotation {hours}:{mins} differs from elapsed time.")
        entries[line] = dict(line=line, path=path, lo=lo, hi=hi, exclusive=0, contested=0)
    return entries, diagnostics


def local(second, zone):
    return datetime.fromtimestamp(second, timezone.utc).astimezone(zone)


def offset(second, zone):
    return int(local(second, zone).utcoffset().total_seconds())


def civil_pieces(lo, hi, zone):
    """Split UTC at actual local midnight and offset transitions, including date reversals."""
    while lo < hi:
        seconds_east = offset(lo, zone)
        until_midnight = 86400 - (lo + seconds_east) % 86400
        # IANA offset transitions are separated by more than twelve hours.
        stop = min(hi, lo + 43200, lo + until_midnight)
        if stop - lo > 1 and offset(stop - 1, zone) != seconds_east:
            left, right = lo, stop - 1
            while right - left > 1:
                mid = (left + right) // 2
                if offset(mid, zone) == seconds_east:
                    left = mid
                else:
                    right = mid
            stop = right
        yield local(lo, zone).date().isoformat(), lo, stop
        lo = stop


def minutes(seconds):
    return seconds // 60 if seconds % 60 == 0 else seconds / 60


def audit(source, name, zone, fold):
    entries, diagnostics = read_clocks(source, zone, fold)
    events = defaultdict(list)
    for line, entry in entries.items():
        events[entry["lo"]].append((True, line))
        events[entry["hi"]].append((False, line))
    daily, segments, active = {}, [], set()
    previous = None
    for position in sorted(events):
        if active:
            lines = sorted(active)
            count = len(lines)
            allocation = "contested" if count > 1 else "exclusive"
            for line in lines:
                entries[line][allocation] += position - previous
            for day, lo, hi in civil_pieces(previous, position, zone):
                duration = hi - lo
                row = daily.setdefault(day, dict.fromkeys(METRICS, 0))
                row["worked"] += duration
                row["logged"] += count * duration
                row[allocation] += duration
                row["excess"] += (count - 1) * duration
                if segments and (segments[-1]["day"], segments[-1]["hi"], segments[-1]["lines"]) == (day, lo, lines):
                    segments[-1]["hi"] = hi
                else:
                    segments.append(dict(day=day, lo=lo, hi=hi, lines=lines))
        for add, line in events[position]:
            if add:
                active.add(line)
            else:
                active.remove(line)
        previous = position

    def label_bounds(row):
        lo, hi = row.pop("lo"), row.pop("hi")
        row.update(start=local(lo, zone).isoformat(), end=local(hi, zone).isoformat(), seconds=hi-lo)

    for segment in segments:
        label_bounds(segment)
    for entry in entries.values():
        label_bounds(entry)
        for field in ("exclusive", "contested"):
            entry[field] = minutes(entry[field])
    return dict(schema=1, source=name, timezone=zone.key, fold=fold, unit="minutes",
                totals={k: minutes(sum(d[k] for d in daily.values())) for k in METRICS},
                days=[dict(day=day, **{k: minutes(n) for k, n in daily[day].items()}) for day in sorted(daily)],
                entries=list(entries.values()), segments=segments, diagnostics=diagnostics)


def show(report, fmt):
    if fmt == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if fmt == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=("day", *METRICS), lineterminator="\n")
        writer.writeheader()
        writer.writerows(report["days"])
    else:
        print(f'Clock Fold  |  {report["source"]}  |  {report["timezone"]}  |  fold={report["fold"]}')
        print("\nMinutes per local day")
        print(f'{"Day":<12}' + "".join(f"{k:>12}" for k in METRICS))
        for day in [*report["days"], dict(day="TOTAL", **report["totals"])]:
            print(f'{day["day"]:<12}' + "".join(f"{day[k]:>12.8g}" for k in METRICS))
        entries = {r["line"]: " / ".join(r["path"]) or "(file level)" for r in report["entries"]}
        conflicted = [s for s in report["segments"] if len(s["lines"]) > 1]
        print(f"\nContested segments ({len(conflicted)})")
        for s in conflicted:
            owners = ", ".join(f'L{line} {entries[line]}' for line in s["lines"])
            print(f'  {s["start"]} → {s["end"]}  {minutes(s["seconds"]):g} min  {owners}')
    stream = sys.stderr if fmt == "csv" else sys.stdout
    for d in report["diagnostics"]:
        print(f'L{d["line"]} [{d["code"]}] {d["message"]}', file=stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 Org file or - for stdin")
    parser.add_argument("--tz", required=True, help="IANA zone used for the input and local days")
    parser.add_argument("--fold", choices=("reject", "earlier", "later"), default="reject",
                        help="how to interpret repeated local times (default: reject the entry)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text")
    args = parser.parse_args()
    try:
        zone = ZoneInfo(args.tz)
    except (ZoneInfoNotFoundError, ValueError):
        parser.error(f"Unknown IANA timezone {args.tz!r}. Check spelling and system tzdata.")
    try:
        if args.input == "-":
            source, name = sys.stdin.buffer.read().decode("utf-8-sig"), "<stdin>"
        else:
            path = Path(args.input)
            source, name = path.read_text(encoding="utf-8-sig"), path.name
    except (OSError, UnicodeError) as exc:
        parser.error(f"Could not read UTF-8 input: {exc}")
    show(audit(source, name, zone, args.fold), args.format)


if __name__ == "__main__":
    main()
