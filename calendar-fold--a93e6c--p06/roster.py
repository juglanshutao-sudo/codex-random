"""Expand weekly civil-time rules, then compare real intervals on one timeline."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from functools import lru_cache
import json
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class InputError(ValueError):
    pass


@lru_cache(maxsize=256)
def tz(name):
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise InputError(f"Unknown IANA time zone: {name!r}") from exc


def text_field(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise InputError(f"{key} must contain 1–200 characters")
    if value != value.strip() or any(not ch.isprintable() for ch in value):
        raise InputError(f"{key} contains outer spaces or a control character")
    return value


def identifier(obj, key):
    value = text_field(obj, key)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value):
        raise InputError(f"{key} must be a lowercase ASCII identifier (max 64)")
    return value


def iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise InputError("Dates use YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise InputError(f"Invalid date: {value}") from exc


def number(obj, key, lo, hi):
    value = obj.get(key)
    if type(value) is not int or not lo <= value <= hi:
        raise InputError(f"{key} must be an integer in {lo}..{hi}")
    return value


def choice(obj, key, choices):
    value = obj.get(key)
    if value not in choices:
        raise InputError(f"{key} must be one of {', '.join(choices)}")
    return value


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise InputError(f"Required fields: {keys}")


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    resource: str
    zone: str
    weekday: int
    at: time
    minutes: int


@dataclass(frozen=True)
class Plan:
    id: str
    begin: date
    end: date
    gap: str
    fold: str
    rules: tuple


def read_plan(path):
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"Repeated JSON key: {key}")
            result[key] = value
        return result
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
    fields(data, "id from through gap fold rules")
    begin, end = iso_date(data["from"]), iso_date(data["through"])
    if not (1970 <= begin.year <= end.year <= 2099 and 0 <= (end - begin).days <= 731):
        raise InputError("Use an inclusive range of 1–732 days between 1970 and 2099")
    if not isinstance(data["rules"], list) or not 1 <= len(data["rules"]) <= 128:
        raise InputError("Supply 1–128 weekly rules")
    rules = []
    for i, entry in enumerate(data["rules"], start=1):
        try:
            fields(entry, "id title resource zone weekday at minutes")
            at = text_field(entry, "at")
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", at, flags=re.ASCII):
                raise InputError("at uses 24-hour HH:MM")
            zone = text_field(entry, "zone")
            tz(zone)
            rules.append(Rule(identifier(entry, "id"), text_field(entry, "title"),
                              text_field(entry, "resource"), zone, number(entry, "weekday", 1, 7),
                              time.fromisoformat(at), number(entry, "minutes", 1, 10080)))
        except InputError as exc:
            raise InputError(f"Rule {i}: {exc}") from exc
    if len({r.id for r in rules}) != len(rules):
        raise InputError("Rule identifiers must be unique")
    return Plan(identifier(data, "id"), begin, end, choice(data, "gap", ("skip", "shift")),
                choice(data, "fold", ("early", "late")), tuple(rules))


@dataclass(frozen=True)
class Resolution:
    state: str
    candidates: tuple
    start: datetime | None
    adjusted: datetime | None


def resolve_time(wall, zone_name, gap, fold):
    zone = tz(zone_name)
    projections = sorted({wall.replace(tzinfo=zone, fold=f).astimezone(UTC) for f in (0, 1)})
    valid = tuple(u for u in projections if u.astimezone(zone).replace(tzinfo=None) == wall)
    if len(valid) == 1:
        return Resolution("normal", valid, valid[0], valid[0].astimezone(zone))
    if len(valid) == 2:
        start = valid[0] if fold == "early" else valid[1]
        return Resolution("fold-" + fold, valid, start, start.astimezone(zone))
    if gap == "skip":
        return Resolution("gap-skip", (), None, None)
    # The later projection preserves the position within the jump, even for 30m or 24h.
    start = projections[-1]
    return Resolution("gap-shift", (), start, start.astimezone(zone))


@dataclass(frozen=True)
class Occurrence:
    uid: str
    rule: Rule
    wall: datetime
    resolution: Resolution

    @property
    def end(self):
        return self.resolution.start + timedelta(minutes=self.rule.minutes)


def expand(plan):
    rows = []
    for rule in plan.rules:
        day = plan.begin + timedelta(days=(rule.weekday - plan.begin.isoweekday()) % 7)
        while day <= plan.end:
            wall = datetime.combine(day, rule.at)
            uid = f"{plan.id}.{rule.id}.{day:%Y%m%d}@calendarfold.local"
            rows.append(Occurrence(uid, rule, wall, resolve_time(wall, rule.zone, plan.gap, plan.fold)))
            day += timedelta(days=7)
    return sorted(rows, key=lambda row: (row.wall, row.rule.id))


@dataclass(frozen=True)
class Conflict:
    a: Occurrence
    b: Occurrence
    start: datetime
    end: datetime


def conflicts(rows):
    by_resource = defaultdict(list)
    for row in rows:
        if row.resolution.start is not None:
            by_resource[row.rule.resource].append(row)
    for group in by_resource.values():
        active = []
        for row in sorted(group, key=lambda item: (item.resolution.start, item.uid)):
            start = row.resolution.start
            active = [other for other in active if other.end > start]
            for other in active:
                yield Conflict(other, row, start, min(other.end, row.end))
            active.append(row)
