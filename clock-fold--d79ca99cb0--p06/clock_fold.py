#!/usr/bin/env python3
"""Audit local Org CLOCK records using IANA timezone data."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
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


def possible_instants(stamp, zone):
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
    return sorted(candidates)


def source_digest(source):
    # Files and standard input share an identity across platforms with CRLF line endings.
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def read_choices(path, source, zone):
    document = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(document, dict) or document.get("schema") != "clock-fold/choices-2":
        raise ValueError("Unsupported choices document. Regenerate it with --format choices.")
    if document.get("timezone") != zone.key or document.get("source_sha256") != source_digest(source):
        raise ValueError("Source or timezone changed. Generate fresh choices and review the records again.")
    if not isinstance(document.get("records"), list):
        raise ValueError("Expected a list of choices records.")
    records = {}
    for row in document["records"]:
        if not isinstance(row, dict) or type(row.get("line")) is not int or row["line"] < 1:
            raise ValueError("Invalid choices record line.")
        if row["line"] in records:
            raise ValueError(f'Duplicate choices for line {row["line"]}.')
        records[row["line"]] = row
    return records


def candidate_interpretations(instants, zone, annotation):
    """Enumerate positive elapsed intervals and retain the choices that distinguish them."""
    result = []
    for i, lo in enumerate(instants["start"]):
        for j, hi in enumerate(instants["end"]):
            if hi <= lo:
                continue
            selection = {}
            for key, index in (("start", i), ("end", j)):
                if len(instants[key]) == 2:
                    selection[key] = ("earlier", "later")[index]
            result.append(dict(select=selection, start=local(lo, zone).isoformat(),
                               end=local(hi, zone).isoformat(), seconds=hi-lo,
                               matches_annotation=None if annotation is None else hi-lo == annotation))
    return result


def checked_selection(row, saved):
    if saved is None:
        return row["select"]
    if saved.get("path") != row["path"] or saved.get("clock") != row["clock"]:
        raise ValueError(f'Line {row["line"]} no longer identifies the reviewed CLOCK.')
    if saved.get("candidates") != row["candidates"]:
        raise ValueError(f'Line {row["line"]} has different time interpretations. Regenerate and review.')
    selection = saved.get("select")
    if not isinstance(selection, dict) or selection.keys() != row["select"].keys():
        raise ValueError(f'Line {row["line"]} has different repeated endpoints.')
    if any(value not in (None, "earlier", "later") for value in selection.values()):
        raise ValueError(f'Line {row["line"]} expects earlier, later or null.')
    return selection


def read_clocks(source, zone, fold, choices):
    entries, diagnostics, headings, reviews = {}, [], [], []
    pending = dict(choices)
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
            instants = {"start": possible_instants(start, zone), "end": possible_instants(end, zone)}
        except StampError as error:
            flag(error.code, str(error))
            continue
        annotation = None if hours is None else (int(hours) * 60 + int(mins)) * 60
        repeated = {key: None for key, values in instants.items() if len(values) == 2}
        selected = {}
        if repeated:
            row = dict(line=line, path=path, clock=raw, select=repeated,
                       candidates=candidate_interpretations(instants, zone, annotation))
            row["select"] = checked_selection(row, pending.pop(line, None))
            reviews.append(row)
            selected = {key: (value or fold) for key, value in row["select"].items()}
            unresolved = [key for key, value in selected.items() if value == "reject"]
            if unresolved:
                flag("ambiguous", f"Repeated {', '.join(unresolved)}. Verify with --format choices.")
                continue
        lo = instants["start"][-1 if selected.get("start") == "later" else 0]
        hi = instants["end"][-1 if selected.get("end") == "later" else 0]
        if hi <= lo:
            flag("nonpositive", "Clock ends at or before its start in absolute time.")
            continue
        if selected:
            flag("fold-resolved", "Applied " + ", ".join(f"{key}={value}" for key, value in selected.items()) + ".")
        if annotation is not None and annotation != hi - lo:
            flag("duration-mismatch", f"Org annotation {hours}:{mins} differs from elapsed time.")
        entries[line] = dict(line=line, path=path, lo=lo, hi=hi, exclusive=0, contested=0)
        if selected:
            entries[line]["fold_choices"] = selected
    if pending:
        raise ValueError(f"Choices refer to missing or inapplicable records at lines {sorted(pending)}.")
    return entries, diagnostics, reviews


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


def audit(source, name, zone, fold, choices, form_only=False):
    entries, diagnostics, reviews = read_clocks(source, zone, fold, choices)
    if form_only:
        return dict(schema="clock-fold/choices-2", timezone=zone.key,
                    source_sha256=source_digest(source), records=reviews)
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
    if fmt in ("choices", "json"):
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
    parser.add_argument("--format", choices=("text", "json", "csv", "choices"), default="text",
                        help="choices emits a review form with possible elapsed durations and endpoint offsets")
    parser.add_argument("--choices", type=Path, metavar="FILE", help="apply reviewed per-endpoint choices JSON")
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
    if args.choices and args.fold != "reject":
        parser.error("--choices requires --fold reject so unchecked records remain visible.")
    try:
        choices = read_choices(args.choices, source, zone) if args.choices else {}
        report = audit(source, name, zone, args.fold, choices, args.format == "choices")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    show(report, args.format)


if __name__ == "__main__":
    main()
