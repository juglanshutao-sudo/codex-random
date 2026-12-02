"""Interval Choir — find continuous staffing and fixed-roster rehearsal windows."""
import argparse
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class InputError(ValueError):
    """An actionable input diagnosis."""


def zone_for(label, field):
    if not isinstance(label, str) or not label:
        raise InputError(f"{field}: enter an IANA time zone such as America/New_York")
    try:
        return ZoneInfo(label)
    except (ValueError, ZoneInfoNotFoundError):
        raise InputError(f"{field}: unknown IANA zone {label!r}; check spelling and installed tzdata") from None


def instant(value, fold, zone, field):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", value):
        raise InputError(f"{field}: expected local YYYY-MM-DDTHH:MM")
    try:
        wall = datetime.fromisoformat(value)
    except ValueError:
        raise InputError(f"{field}: invalid date or time {value!r}") from None
    choices = {}
    for occurrence in (0, 1):
        utc = wall.replace(tzinfo=zone, fold=occurrence).astimezone(timezone.utc)
        back = utc.astimezone(zone)
        if back.replace(tzinfo=None) == wall and back.fold == occurrence:
            choices[occurrence] = utc
    if not choices:
        raise InputError(f"{field}: {value} does not exist in {zone}; choose a valid local time")
    if fold is None:
        if len(choices) == 2:
            raise InputError(f"{field}: {value} occurs twice in {zone}; set {field.split('.')[-1]}_fold to 0 (first) or 1 (second)")
        return choices[0]
    if type(fold) is not int or fold not in choices:
        raise InputError(f"{field}_fold: valid choices for {value} in {zone}: {list(choices)}")
    return choices[fold]


def fields(obj, required, optional, field):
    if not isinstance(obj, dict):
        raise InputError(f"{field}: expected an object")
    missing = sorted(required - obj.keys())
    extra = sorted(obj.keys() - required - optional)
    if missing:
        raise InputError(f"{field}: missing {', '.join(missing)}")
    if extra:
        raise InputError(f"{field}: unknown field {extra[0]!r}")


def parse(data):
    fields(data, {"quorum", "min_minutes", "display_zone", "availability"}, set(), "schedule")
    for item in ("quorum", "min_minutes"):
        if type(data[item]) is not int or data[item] < 1:
            raise InputError(f"{item}: enter a positive whole number")
    zone = zone_for(data["display_zone"], "display_zone")
    if not isinstance(data["availability"], list):
        raise InputError("availability: expected a list of records")
    intervals = defaultdict(list)
    for index, row in enumerate(data["availability"]):
        key = f"availability[{index}]"
        fields(row, {"person", "zone", "start", "end"}, {"start_fold", "end_fold"}, key)
        person = row["person"]
        if not isinstance(person, str) or not person.strip() or person != person.strip() or not person.isprintable():
            raise InputError(f"{key}.person: enter a printable name without outer spaces")
        location = zone_for(row["zone"], key + ".zone")
        ends = []
        for endpoint in ("start", "end"):
            flag = endpoint + "_fold"
            if flag in row and row[flag] is None:
                raise InputError(f"{key}.{flag}: omit or use 0 or 1")
            ends.append(instant(row[endpoint], row.get(flag), location, f"{key}.{endpoint}"))
        start, end = ends
        if end <= start:
            raise InputError(f"{key}: end must follow start in elapsed time; use the next date for overnight availability")
        intervals[person].append((start, end))
    return intervals, zone


def merged(rows):
    union = []
    for start, end in sorted(rows):
        if union and start <= union[-1][1]:
            union[-1] = (union[-1][0], max(end, union[-1][1]))
        else:
            union.append((start, end))
    return union


def elapsed(start, end):
    return int((end - start).total_seconds())


def windows(intervals, quorum, min_seconds):
    starts = defaultdict(list)
    stops = defaultdict(list)
    for person, rows in intervals.items():
        for start, end in merged(rows):
            starts[start].append((person, end))
            stops[end].append(person)
    times = sorted(starts.keys() | stops.keys())
    active = {}
    segments, relay, fixed = [], [], []
    for t, next_t in zip(times, times[1:]):
        for person in stops[t]:
            del active[person]
        active.update(starts[t])
        roster = sorted(active)
        segments.append((t, next_t, roster))
        if len(roster) < quorum:
            continue
        if relay and relay[-1][1] == t:
            relay[-1] = (relay[-1][0], next_t)
        else:
            relay.append((t, next_t))
        if starts[t]:
            # At t the q-th latest departure caps a fixed group's rehearsal.
            # Equal or earlier ends are contained in an earlier candidate.
            end = sorted(active.values(), reverse=True)[quorum - 1]
            if elapsed(t, end) >= min_seconds and (not fixed or end > fixed[-1][1]):
                fixed.append((t, end, sorted(name for name, leave in active.items() if leave >= end)))
    relay = [(s, e) for s, e in relay if elapsed(s, e) >= min_seconds]
    return segments, relay, fixed


def report(data):
    intervals, zone = parse(data)
    segments, relay, fixed = windows(intervals, data["quorum"], data["min_minutes"] * 60)

    def span(start, end):
        return {"start": start.astimezone(zone).isoformat(), "end": end.astimezone(zone).isoformat(),
                "seconds": elapsed(start, end)}

    return {
        "display_zone": str(zone), "quorum": data["quorum"], "min_minutes": data["min_minutes"],
        "participants": sorted(intervals),
        "segments": [dict(span(s, e), count=len(names), members=names) for s, e, names in segments],
        "quorum_windows": [span(s, e) for s, e in relay],
        "fixed_windows": [dict(span(s, e), members=names) for s, e, names in fixed],
    }


def human(result):
    lines = [f"Interval Choir | {result['display_zone']} | {result['quorum']} members | minimum {result['min_minutes']} min"]
    for field, title in (("fixed_windows", "Rehearsal windows (same members throughout)"),
                         ("quorum_windows", "Quorum coverage (members may rotate)"),
                         ("segments", "Attendance timeline")):
        lines.extend(["", title])
        if not result[field]:
            lines.append("  (none)")
        for row in result[field]:
            minutes, seconds = divmod(row["seconds"], 60)
            duration = f"{minutes} min" + (f" {seconds} s" if seconds else "")
            line = f"  {row['start']} → {row['end']}  ({duration})"
            if "members" in row:
                line += f"  {len(row['members'])} · " + json.dumps(row["members"], ensure_ascii=False)
            lines.append(line)
    return "\n".join(lines)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def save(path, body):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        temp = out.name
        try:
            out.write(body)
            out.close()
            os.replace(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("schedule", type=Path, help="UTF-8 JSON; see examples/fall.json")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("-o", "--output", type=Path, help="replace a report atomically; defaults to stdout")
    args = p.parse_args()
    try:
        if args.output and args.output.exists() and args.schedule.samefile(args.output):
            raise InputError("choose an output different from the input schedule")
        data = json.loads(args.schedule.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        result = report(data)
        body = (human(result) if args.format == "text" else json.dumps(result, ensure_ascii=False, indent=2)) + "\n"
        if args.output:
            save(args.output, body)
        else:
            sys.stdout.write(body)
    except OverflowError:
        p.exit(2, "interval-choir: time outside the supported date range after zone conversion\n")
    except (ValueError, OSError, RecursionError) as exc:
        p.exit(2, f"interval-choir: {exc}\n")


if __name__ == "__main__":
    main()
