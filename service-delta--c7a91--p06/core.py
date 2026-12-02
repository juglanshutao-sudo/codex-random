"""Service-date arithmetic used by the schedule differ (stdlib only)."""
from collections import defaultdict
from datetime import date
import re

WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def parse_date(value):
    if not re.fullmatch(r"[0-9]{8}", value):
        raise ValueError(f"expected YYYYMMDD, got {value!r}")
    return date(int(value[:4]), int(value[4:6]), int(value[6:]))


def seconds(value):
    if not re.fullmatch(r"[0-9]{1,2}:[0-5][0-9]:[0-5][0-9]", value):
        raise ValueError(f"invalid service-day time {value!r}")
    hours, minutes, sec = map(int, value.split(":"))
    return hours * 3600 + minutes * 60 + sec


def clock(value):
    return f"{value // 3600:02d}:{value // 60 % 60:02d}:{value % 60:02d}"


def calendar_decision(day, rule, exception):
    """Return (is active, source). An exception can define a service by itself."""
    if exception:
        kind, line = exception
        return kind == "1", {"file": "calendar_dates.txt", "line": line, "exception_type": kind}
    if rule:
        start, end, mask, line = rule
        weekday = WEEK[day.weekday()]
        in_range = start <= day <= end
        enabled = mask[day.weekday()] == "1"
        return in_range and enabled, {"file": "calendar.txt", "line": line, "weekday": weekday,
                                      "weekday_enabled": enabled, "in_range": in_range}
    return False, None


def cancel(before, after):
    """Trips are (seconds, trip_id). Match the same ID first, then lexically."""
    groups = defaultdict(lambda: (set(), set()))
    for side, trips in enumerate((before, after)):
        for timestamp, trip_id in trips:
            groups[timestamp][side].add(trip_id)
    kept = 0
    removed, added = [], []
    for timestamp, (left, right) in sorted(groups.items()):
        common = left & right
        left, right = sorted(left - common), sorted(right - common)
        paired = min(len(left), len(right))
        kept += len(common) + paired
        removed.extend((timestamp, trip) for trip in left[paired:])
        added.extend((timestamp, trip) for trip in right[paired:])
    return kept, removed, added
