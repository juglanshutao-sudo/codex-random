"""ACP pacing and service-window planning. All interval arithmetic uses UTC."""
import csv
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

LIMITS = {200: 810, 300: 1200, 400: 1620, 600: 2400, 1000: 4500}
BANDS = [(200, 34, 15), (400, 32, 15), (600, 30, 15),
         (1000, 28, Fraction("11.428")), (1200, 26, Fraction("13.333"))]
ROLES = {"start": "Timed start", "control": "Advisory pacing", "finish": "Timed finish"}
STAMP = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?\Z", re.ASCII)
UTC = timezone.utc


def words(value, label):
    if not isinstance(value, str) or not value.strip() or not value.strip().isprintable():
        raise ValueError(f"{label} needs non-empty, single-line text")
    return value.strip()


def zone(value):
    try:
        return ZoneInfo(words(value, "timezone"))
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown IANA timezone {value!r}") from exc


def instant(value, local_zone):
    """Accept a wall time only if its zone maps it to exactly one instant."""
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("use YYYY-MM-DDTHH:MM with an optional numeric UTC offset")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    naive = parsed.replace(tzinfo=None)
    options = set()
    for fold in (0, 1):
        local = naive.replace(tzinfo=local_zone, fold=fold)
        candidate = local.astimezone(UTC)
        if candidate.astimezone(local_zone).replace(tzinfo=None) == naive:
            if parsed.tzinfo is None or local.utcoffset() == parsed.utcoffset():
                options.add(candidate)
    if not options:
        raise ValueError(f"{value} does not exist or has the wrong UTC offset in {local_zone}")
    if len(options) != 1:
        raise ValueError(f"{value} occurs twice in {local_zone}; specify its numeric UTC offset")
    return options.pop()


def kilometers(raw, unit):
    if not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,9})?", raw):
        raise ValueError("distance must be a nonnegative decimal with up to nine decimal places")
    if unit not in {"km", "mi"}:
        raise ValueError("unit must be km or mi")
    return Decimal(raw) * (Decimal("1.609344") if unit == "mi" else 1)


def clock_minutes(km, role, nominal):
    if role == "start":
        return (0, 60)
    remaining = nominal if role == "finish" else int(km)
    fast = slow = Fraction(0)
    previous = 0
    for boundary, max_speed, min_speed in BANDS:
        length = min(boundary - previous, remaining)
        fast += Fraction(length * 60, max_speed)
        slow += Fraction(length * 60, min_speed)
        remaining -= length
        if remaining == 0:
            break
        previous = boundary
    if role == "finish":
        slow = LIMITS[nominal]
    elif int(km) < 60:
        slow = 60 + int(km) * 3
    return (int(fast + Fraction(1, 2)), int(slow + Fraction(1, 2)))


@dataclass(frozen=True)
class Event:
    name: str
    nominal: int
    start: datetime
    zone: ZoneInfo


@dataclass(frozen=True)
class Shift:
    begin: datetime
    end: datetime
    lead: str
    service: str


@dataclass
class Station:
    id: str
    role: str
    name: str
    address: str
    proof: str
    raw: str
    unit: str
    km: Decimal
    clock_km: int
    zone: ZoneInfo
    open_min: int
    close_min: int
    begin: datetime
    end: datetime
    shifts: list = field(default_factory=list)


def read_event(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        nominal = data["distance_km"]
        if type(nominal) is not int or nominal not in LIMITS:
            raise ValueError("distance_km must be an ACP standard of 200, 300, 400, 600 or 1000")
        z = zone(data["timezone"])
        return Event(words(data["name"], "name"), nominal, instant(data["start"], z), z)
    except (ValueError, KeyError, OverflowError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def rows(path, required, optional=()):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            names = reader.fieldnames or []
            missing = set(required) - set(names)
            extra = set(names) - set(required) - set(optional)
            if missing or extra or len(names) != len(set(names)):
                raise ValueError(f"{path}: check header (missing {sorted(missing)}, unexpected {sorted(extra)}, duplicate headers must be removed)")
            for row in reader:
                if None in row or None in row.values():
                    raise ValueError(f"{path}:{reader.line_num}: expected {len(names)} fields")
                yield reader.line_num, {k: v.strip() for k, v in row.items()}
        except csv.Error as exc:
            raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc


def read_stations(path, event):
    stations = []
    ids = set()
    for line, row in rows(path, ("id", "role", "name", "address", "proof", "distance", "unit"), ("timezone",)):
        try:
            sid = words(row["id"], "id")
            if sid in ids:
                raise ValueError(f"duplicate station id {sid}")
            role = row["role"]
            km = kilometers(row["distance"], row["unit"])
            if not stations:
                if role != "start" or km != 0:
                    raise ValueError("the first row must be start at distance 0")
            elif role not in ("control", "finish") or stations[-1].role == "finish":
                raise ValueError("use control rows between a single start and the final finish")
            elif km <= stations[-1].km:
                raise ValueError("actual cumulative distance must increase")
            if km > Decimal(event.nominal) * Decimal("1.2"):
                raise ValueError("route exceeds 120% of the published distance")
            if role == "finish" and km < event.nominal:
                raise ValueError("actual finish is shorter than the published distance")
            z = zone(row["timezone"]) if row.get("timezone") else event.zone
            o, c = clock_minutes(km, role, event.nominal)
            stations.append(Station(sid, role, words(row["name"], "name"), words(row["address"], "address"),
                                    words(row["proof"], "proof"), row["distance"], row["unit"], km,
                                    event.nominal if role == "finish" else int(km), z, o, c,
                                    event.start + timedelta(minutes=o), event.start + timedelta(minutes=c)))
            ids.add(sid)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{path}:{line}: {exc}") from exc
    if len(stations) < 2 or stations[-1].role != "finish":
        raise ValueError(f"{path}: provide start and finish rows")
    return stations


def load(event_path, route_path, shifts_path=None):
    event = read_event(Path(event_path))
    stations = read_stations(Path(route_path), event)
    index = {s.id: s for s in stations}
    if shifts_path:
        for line, row in rows(Path(shifts_path), ("station", "from", "until", "lead", "service")):
            try:
                station = index.get(row["station"])
                if station is None:
                    raise ValueError(f"unknown station id {row['station']!r}")
                begin = instant(row["from"], station.zone)
                end = instant(row["until"], station.zone)
                if end <= begin:
                    raise ValueError("shift end must follow its start in elapsed time")
                station.shifts.append(Shift(begin, end, words(row["lead"], "lead"), words(row["service"], "service")))
            except (ValueError, OverflowError) as exc:
                raise ValueError(f"{shifts_path}:{line}: {exc}") from exc
    for station in stations:
        station.shifts.sort(key=lambda shift: (shift.begin, shift.end, shift.lead, shift.service))
    return event, stations


def coverage(station):
    """Partition the reference window into disjoint staffed and unstaffed slices."""
    merged = []
    for shift in station.shifts:
        left, right = max(station.begin, shift.begin), min(station.end, shift.end)
        if left >= right:
            continue
        if merged and left <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], right))
        else:
            merged.append((left, right))
    cursor = station.begin
    for left, right in merged:
        if cursor < left:
            yield "gap", cursor, left
        yield "staffed", left, right
        cursor = right
    if cursor < station.end:
        yield "gap", cursor, station.end
