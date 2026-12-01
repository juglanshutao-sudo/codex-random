"""Structural iCalendar reader restricted to fields used for scheduled VEVENT alarms."""
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from alarm_time import AuditError, duration, repeat_times, stamp
from embedded_zone import EmbeddedZones, UnsupportedZone


@dataclass
class Property:
    value: str
    params: dict
    line: int


@dataclass
class Component:
    name: str
    line: int
    props: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def one(self, name, required=False):
        found = self.props.get(name, [])
        if len(found) > 1:
            raise AuditError(f"line {found[1].line}: duplicate {name} in {self.name}")
        if required and (not found or not found[0].value):
            raise AuditError(f"line {self.line}: {self.name} requires {name}")
        return found[0] if found else None

    def text(self, name):
        p = self.one(name)
        return p.value if p else ""


def split_property(line, number):
    quoted = False
    parts = []
    start = 0
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif not quoted and c in ";:":
            parts.append(line[start:i])
            start = i + 1
            if c == ":":
                break
    else:
        raise AuditError(f"line {number}: expected a content-line colon")
    name = parts[0].upper()
    if not re.fullmatch(r"[A-Z0-9-]+", name):
        raise AuditError(f"line {number}: invalid property name")
    params = {}
    for s in parts[1:]:
        key, equal, val = s.partition("=")
        key = key.upper()
        if not equal or not key or key in params:
            raise AuditError(f"line {number}: invalid/duplicate parameter {key!r}")
        params[key] = val.strip('"')
    return name, Property(line[start:], params, number)


def parse_file(path):
    # Unfold octets before decoding, including folds inside a UTF-8 sequence.
    raw = Path(path).read_bytes()
    lines = []
    for n, part in enumerate(raw.split(b"\n"), 1):
        part = part.removesuffix(b"\r")
        if part.startswith((b" ", b"\t")):
            if not lines:
                raise AuditError(f"line {n}: orphan continuation")
            lines[-1][1].extend(part[1:])
        elif part:
            lines.append((n, bytearray(part)))
    stack = []
    roots = []
    for number, data in lines:
        name, prop = split_property(data.decode("utf-8-sig" if number == 1 else "utf-8"), number)
        if name == "BEGIN":
            item = Component(prop.value.upper(), number)
            (stack[-1].children if stack else roots).append(item)
            stack.append(item)
        elif name == "END":
            if not stack or stack[-1].name != prop.value.upper():
                raise AuditError(f"line {number}: unmatched END:{prop.value}")
            stack.pop()
        elif stack:
            stack[-1].props.setdefault(name, []).append(prop)
        else:
            raise AuditError(f"line {number}: {name} outside component")
    if stack or len(roots) != 1 or roots[0].name != "VCALENDAR":
        raise AuditError("expected one complete VCALENDAR")
    if roots[0].text("VERSION") != "2.0":
        raise AuditError("expected VERSION:2.0")
    return roots[0]


class OutOfScope(AuditError):
    """The entire UID must be excluded from both sides."""


def zone(key):
    try:
        return ZoneInfo(key)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise AuditError(f"unknown IANA time zone {key!r}") from exc


def timestamp(prop, floating_zone, embedded):
    raw = prop.value.upper()
    kind = prop.params.get("VALUE", "DATE-TIME").upper()
    tzid = prop.params.get("TZID")
    if tzid and (kind == "DATE" or raw.endswith("Z")):
        raise AuditError(f"line {prop.line}: TZID conflicts with DATE or UTC")
    if kind == "DATE" and re.fullmatch(r"[0-9]{8}", raw):
        fmt = "%Y%m%d"
    elif kind == "DATE-TIME" and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z?", raw):
        fmt = "%Y%m%dT%H%M%S"
    else:
        raise AuditError(f"line {prop.line}: invalid {kind} value {raw!r}")
    try:
        moment = datetime.strptime(raw.removesuffix("Z"), fmt)
    except ValueError as exc:
        raise AuditError(f"line {prop.line}: {exc}") from exc
    if raw.endswith("Z"):
        return moment.replace(tzinfo=UTC)
    if tzid:
        if tzid in embedded:
            try:
                tz = embedded.resolve(tzid)
            except UnsupportedZone as exc:
                raise OutOfScope(f"line {prop.line}: {exc}") from exc
        else:
            tz = zone(tzid)
    elif floating_zone:
        tz = floating_zone
    else:
        raise OutOfScope(f"line {prop.line}: DATE or floating time needs an explicit zone")
    # RFC 5545 §3.3.5 first occurrence at a fold; pre-gap offset at a gap.
    return moment.replace(tzinfo=tz, fold=0)


def event_schedule(event, floating_zone, embedded):
    start_prop = event.one("DTSTART", True)
    start = timestamp(start_prop, floating_zone, embedded)
    end_prop, span_prop = event.one("DTEND"), event.one("DURATION")
    if end_prop and span_prop:
        raise AuditError("DTEND and DURATION are mutually exclusive")
    start_kind = start_prop.params.get("VALUE", "DATE-TIME").upper()
    end = None
    if end_prop:
        if start_kind != end_prop.params.get("VALUE", "DATE-TIME").upper():
            raise AuditError("DTEND and DTSTART value types differ")
        end = timestamp(end_prop, floating_zone, embedded)
        if end.astimezone(UTC) <= start.astimezone(UTC):
            raise AuditError("DTEND must be later than DTSTART")
    if span_prop:
        span = duration(span_prop.value)
        if not span.positive or (start_kind == "DATE" and span.clock_part):
            raise AuditError("invalid event DURATION")
        end = span.apply(start)
    firings = []
    if event.text("STATUS").upper() != "CANCELLED":
        for alarm in event.children:
            if alarm.name != "VALARM":
                continue
            try:
                fired = alarm_schedule(alarm, start, end, 100_000 - len(firings))
            except AuditError as exc:
                raise type(exc)(f"VALARM at line {alarm.line}: {exc}") from exc
            firings.extend(fired)
    return {
        "summary": event.text("SUMMARY"), "start_utc": stamp(start),
        "explicit_end_utc": stamp(end) if end else None,
        "status": event.text("STATUS").upper() or None,
        "firings": sorted(firings),
    }


def alarm_schedule(alarm, start, end, budget):
    action = alarm.one("ACTION", True).value.upper()
    trigger = alarm.one("TRIGGER", True)
    kind = trigger.params.get("VALUE", "DURATION").upper()
    related = trigger.params.get("RELATED", "START").upper()
    if kind == "DATE-TIME":
        if "RELATED" in trigger.params or not trigger.value.upper().endswith("Z"):
            raise AuditError("absolute TRIGGER requires UTC and no RELATED")
        first = timestamp(trigger, None, {})
    elif kind == "DURATION":
        if related not in {"START", "END"} or "TZID" in trigger.params:
            raise AuditError("invalid relative TRIGGER parameters")
        if related == "END" and end is None:
            raise AuditError("RELATED=END requires DTEND or event DURATION")
        first = duration(trigger.value).apply(start if related == "START" else end)
    else:
        raise AuditError(f"unsupported TRIGGER VALUE {kind!r}")
    repeat, step = alarm.one("REPEAT"), alarm.one("DURATION")
    if bool(repeat) != bool(step):
        raise AuditError("REPEAT and alarm DURATION must appear together")
    count = 0
    interval = None
    if repeat:
        if not re.fullmatch(r"[+]?[0-9]+", repeat.value):
            raise AuditError("REPEAT must be a nonnegative integer")
        count = int(repeat.value)
        interval = duration(step.value)
        if not interval.positive:
            raise AuditError("alarm DURATION must be positive")
    if count + 1 > budget:
        raise AuditError("event exceeds 100000 expanded firings")
    return [(stamp(t), action) for t in repeat_times(first, interval, count)]


def read_export(path, floating_zone):
    try:
        root = parse_file(path)
        embedded = EmbeddedZones(c for c in root.children if c.name == "VTIMEZONE")
        events = [c for c in root.children if c.name == "VEVENT"]
        groups = {}
        for ev in events:
            uid = ev.one("UID", True).value
            groups.setdefault(uid, []).append(ev)
        schedules, excluded = {}, {}
        for uid, group in groups.items():
            if any(ev.props.keys() & {"RRULE", "RDATE", "EXDATE", "EXRULE", "RECURRENCE-ID"} for ev in group):
                excluded[uid] = "recurring event or detached recurrence"
                continue
            if len(group) != 1:
                raise AuditError(f"ambiguous duplicate UID {uid!r}")
            try:
                schedules[uid] = event_schedule(group[0], floating_zone, embedded)
            except OutOfScope as exc:
                excluded[uid] = str(exc)
            except (ValueError, OverflowError) as exc:
                raise AuditError(f"VEVENT {uid!r} (line {group[0].line}): {exc}") from exc
        return schedules, excluded
    except (ValueError, OSError) as exc:
        raise AuditError(f"{path}: {exc}") from exc
