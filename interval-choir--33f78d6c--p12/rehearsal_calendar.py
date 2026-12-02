"""Create an importable calendar from one chosen report window."""
import json
import re
from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid5


def utc(value):
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def relay_plan(segments, quorum):
    """Fill vacant places with the members who can stay longest; retain incumbents."""
    # For each segment, find when each member next leaves. Segment boundaries
    # also mark unrelated joins and departures, so a member can span many.
    remaining = {}
    eligible = []
    for start, end, members in reversed(segments):
        remaining = {name: remaining.get(name, end) for name in members}
        eligible.append(remaining)
    assigned = set()
    plan = []
    for (start, end, _), until in zip(segments, reversed(eligible)):
        assigned.intersection_update(until)
        needed = quorum - len(assigned)
        if needed:
            # Stable ties follow the Unicode order of the names.
            candidates = sorted(until.keys() - assigned)
            candidates.sort(key=until.get, reverse=True)
            assigned.update(candidates[:needed])
        roster = sorted(assigned)
        if plan and plan[-1][2] == roster:
            plan[-1] = (plan[-1][0], end, roster)
        else:
            plan.append((start, end, roster))
    return plan


def pick(result, selection):
    match = re.fullmatch(r"(fixed|relay):([1-9][0-9]*)", selection)
    if not match:
        raise ValueError("choose a window such as fixed:1 or relay:1 from the text report")
    kind, number = match.groups()
    windows = result["fixed_windows" if kind == "fixed" else "quorum_windows"]
    index = int(number) - 1
    if index >= len(windows):
        raise ValueError(f"{selection}: only {len(windows)} {kind} windows; check the text report")
    window = windows[index]
    start, end = utc(window["start"]), utc(window["end"])
    if kind == "fixed":
        return kind, [(start, end, window["members"])]
    segments = []
    for row in result["segments"]:
        left, right = utc(row["start"]), utc(row["end"])
        if left >= end:
            break
        if left >= start:
            segments.append((left, right, row["members"]))
    return kind, relay_plan(segments, result["quorum"])


def escaped(value):
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def folded(line):
    parts, chunk, size = [], [], 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            parts.append("".join(chunk))
            chunk, size = [" "], 1
        chunk.append(char)
        size += width
    parts.append("".join(chunk))
    return "\r\n".join(parts)


def stamp(moment):
    # strftime("%Y") on some systems omits leading zeros before year 1000.
    return f"{moment.year:04}{moment:%m%dT%H%M%S}Z"


def calendar(result, selection, now=None):
    kind, blocks = pick(result, selection)
    created = stamp(now or datetime.now(timezone.utc))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Interval Choir//Rehearsal Plan//EN", "CALSCALE:GREGORIAN"]
    for i, (start, end, members) in enumerate(blocks, 1):
        identity = json.dumps([kind, stamp(start), stamp(end), members], ensure_ascii=True)
        uid = uuid5(NAMESPACE_URL, "urn:interval-choir:" + identity)
        title = "Rehearsal" if kind == "fixed" else f"Rehearsal relay {i}/{len(blocks)}"
        description = "Roster\n" + "\n".join(members)
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@interval-choir.invalid", f"DTSTAMP:{created}",
                      f"DTSTART:{stamp(start)}", f"DTEND:{stamp(end)}", f"SUMMARY:{title}",
                      "DESCRIPTION:" + escaped(description), "END:VEVENT"])
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(folded, lines)) + "\r\n"
