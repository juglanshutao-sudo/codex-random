"""Compile common RFC 5545 STANDARD/DAYLIGHT observances to an in-memory TZif.

The host's ZoneInfo then provides its usual UTC conversions, gap and fold handling.
Only rules whose complete onset set can be computed are accepted.
"""
from calendar import monthrange
from datetime import datetime, timedelta
from io import BytesIO
import re
import struct
from zoneinfo import ZoneInfo

from alarm_time import AuditError

_EPOCH = datetime(1970, 1, 1)
_WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


class UnsupportedZone(AuditError):
    pass


def civil(raw):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}", raw):
        raise UnsupportedZone(f"unsupported local onset {raw!r}")
    return datetime.strptime(raw, "%Y%m%dT%H%M%S")


def offset(raw):
    match = re.fullmatch(r"([+-])([0-9]{2})([0-9]{2})([0-9]{2})?", raw)
    if not match:
        raise AuditError(f"invalid timezone offset {raw!r}")
    h, m, s = (int(v or 0) for v in match.groups()[1:])
    if h > 23 or m > 59 or s > 59:
        raise AuditError(f"invalid timezone offset {raw!r}")
    return (1 if match[1] == "+" else -1) * (3600 * h + 60 * m + s)


def annual_onsets(rule, start, offset_from):
    fields = {}
    for part in rule.upper().split(";"):
        key, sep, value = part.partition("=")
        if not sep or key in fields:
            raise UnsupportedZone("invalid VTIMEZONE recurrence rule")
        fields[key] = value
    if fields.pop("FREQ", None) != "YEARLY" or fields.keys() - {"BYDAY", "BYMONTHDAY", "BYMONTH", "UNTIL", "INTERVAL"}:
        raise UnsupportedZone(f"unsupported VTIMEZONE RRULE {rule!r}")
    if "BYMONTH" not in fields and fields.keys() & {"BYDAY", "BYMONTHDAY"}:
        raise UnsupportedZone("year-wide BYDAY/BYMONTHDAY needs a broader recurrence evaluator")
    month = int(fields.get("BYMONTH", start.month))
    interval = int(fields.get("INTERVAL", 1))
    if month not in range(1, 13) or interval < 1:
        raise UnsupportedZone("invalid YEARLY month/interval")
    until = fields.get("UNTIL")
    bound = None
    if until:
        bound = civil(until.removesuffix("Z"))
        if until.endswith("Z"):
            bound += timedelta(seconds=offset_from)
    weekday = None
    if "BYDAY" in fields:
        match = re.fullmatch(r"([+-]?[1-5])(MO|TU|WE|TH|FR|SA|SU)", fields["BYDAY"])
        if not match or "BYMONTHDAY" in fields:
            raise UnsupportedZone(f"unsupported VTIMEZONE weekday rule {rule!r}")
        ordinal, weekday = int(match[1]), _WEEKDAYS.index(match[2])
    else:
        day = int(fields.get("BYMONTHDAY", start.day))
        if day == 0 or abs(day) > 31:
            raise UnsupportedZone(f"invalid BYMONTHDAY {day}")
    for year in range(start.year, (bound.year if bound else 9999) + 1, interval):
        first_weekday, n_days = monthrange(year, month)
        if weekday is None:
            n = day if day > 0 else n_days + day + 1
        elif ordinal > 0:
            n = 1 + (weekday - first_weekday) % 7 + 7 * (ordinal - 1)
        else:
            last_weekday = (first_weekday + n_days - 1) % 7
            n = n_days - (last_weekday - weekday) % 7 + 7 * (ordinal + 1)
        if 1 <= n <= n_days:
            candidate = start.replace(year=year, month=month, day=n)
            if candidate >= start and (bound is None or candidate <= bound):
                yield candidate


def _header(n_times, n_types):
    # TZif v2 six counts: UTC indicators, standard indicators, leap seconds,
    # transition instants, offset types and abbreviation table bytes.
    return b"TZif2" + bytes(15) + struct.pack(">6I", 0, 0, 0, n_times, n_types, 8)


def compile_zone(component):
    transitions = {}
    for obs in component.children:
        if obs.name not in {"STANDARD", "DAYLIGHT"} or obs.children:
            raise UnsupportedZone("unknown VTIMEZONE observance")
        if obs.props.keys() & {"EXDATE", "EXRULE"}:
            raise UnsupportedZone("observance exclusions are unsupported")
        start_prop = obs.one("DTSTART", True)
        if start_prop.params and start_prop.params != {"VALUE": "DATE-TIME"}:
            raise UnsupportedZone("unsupported observance DTSTART parameters")
        start = civil(start_prop.value)
        old = offset(obs.one("TZOFFSETFROM", True).value)
        new = offset(obs.one("TZOFFSETTO", True).value)
        daylight = obs.name == "DAYLIGHT"
        onsets = {start}
        for prop in obs.props.get("RDATE", []):
            if prop.params and prop.params != {"VALUE": "DATE-TIME"}:
                raise UnsupportedZone("unsupported observance RDATE parameters")
            onsets.update(civil(s) for s in prop.value.upper().split(","))
        rule = obs.one("RRULE")
        if rule:
            onsets.update(annual_onsets(rule.value, start, old))
        for when in onsets:
            epoch = (when - _EPOCH) // timedelta(seconds=1) - old
            transition = (old, new, daylight)
            if epoch in transitions and transitions[epoch] != transition:
                raise UnsupportedZone("conflicting VTIMEZONE transitions")
            transitions[epoch] = transition
    if not transitions:
        raise UnsupportedZone("empty VTIMEZONE")
    times = sorted(transitions)
    initial = transitions[times[0]][0]
    types = [(initial, False)]
    indices = bytearray()
    for ts in times:
        _, new, daylight = transitions[ts]
        key = (new, daylight)
        if key not in types:
            if len(types) == 256:
                raise UnsupportedZone("too many offset types")
            types.append(key)
        indices.append(types.index(key))
    # A minimal 32-bit block followed by the full signed 64-bit transition table.
    abbrevs = b"STD\0DST\0"
    first = _header(0, 1) + struct.pack(">iBB", initial, 0, 0) + abbrevs
    second = (_header(len(times), len(types)) + struct.pack(f">{len(times)}q", *times)
              + indices + b"".join(struct.pack(">iBB", off, dst, 4 if dst else 0)
                                   for off, dst in types) + abbrevs)
    return ZoneInfo.from_file(BytesIO(first + second + b"\n\n"), key=component.text("TZID"))


class EmbeddedZones:
    def __init__(self, components):
        self.components = {}
        self.cache = {}
        for component in components:
            key = component.one("TZID", True).value
            if key in self.components:
                raise AuditError(f"duplicate embedded TZID {key!r}")
            self.components[key] = component

    def __contains__(self, key):
        return key in self.components

    def resolve(self, key):
        if key not in self.cache:
            try:
                self.cache[key] = compile_zone(self.components[key])
            except (ValueError, OverflowError) as exc:
                self.cache[key] = str(exc)
        result = self.cache[key]
        if isinstance(result, str):
            raise UnsupportedZone(f"embedded VTIMEZONE {key!r}: {result}")
        return result
