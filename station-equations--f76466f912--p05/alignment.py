"""Exact, one-dimensional station equations. One tick is 10^-6 of the route unit."""
import json
from collections import defaultdict
import re
from dataclasses import dataclass

SCALE = 1_000_000
NUMBER = re.compile(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?\Z")
MAX_BLOCK = 10**16 - 1
LABEL = re.compile(r"(-?)([0-9]{1,16})\+([0-9]{1,3}(?:\.[0-9]{1,6})?)\Z")


class InputError(ValueError):
    pass


def number(value):
    if not isinstance(value, str) or not NUMBER.fullmatch(value):
        raise InputError(f"expected decimal text (up to 15 integer and 6 fractional digits), got {value!r}")
    magnitude = value.lstrip("-")
    whole, _, fraction = magnitude.partition(".")
    ticks = int(whole) * SCALE + int(fraction.ljust(6, "0"))
    return -ticks if value.startswith("-") else ticks


def decimal(ticks):
    whole, fraction = divmod(abs(ticks), SCALE)
    digits = f"{whole}.{fraction:06d}".rstrip("0").rstrip(".")
    return "-" + digits if ticks < 0 else digits


def station(value, interval):
    if not isinstance(value, str):
        raise InputError(f"station must be text, got {value!r}")
    if "+" not in value:
        return number(value)
    match = LABEL.fullmatch(value)
    if not match:
        raise InputError(f"invalid station {value!r}")
    sign, whole, remainder = match.groups()
    offset = number(remainder)
    if offset >= interval * SCALE:
        raise InputError(f"remainder in {value!r} must be below {interval}")
    ticks = int(whole) * interval * SCALE + offset
    return -ticks if sign else ticks


def label(ticks, interval):
    block, remainder = divmod(abs(ticks), interval * SCALE)
    offset, dot, fraction = decimal(remainder).partition(".")
    return f"{'-' if ticks < 0 else ''}{block}+{offset.zfill(len(str(interval - 1)))}{dot}{fraction}"


def fields(obj, required, context):
    if not isinstance(obj, dict) or set(obj) != set(required):
        raise InputError(f"{context}: expected fields {', '.join(required)}")


def direction(value):
    if value not in ("inc", "dec"):
        raise InputError(f"direction must be inc or dec, got {value!r}")
    return 1 if value == "inc" else -1


@dataclass(frozen=True)
class Section:
    id: str
    lo: int
    hi: int
    start: int
    sign: int
    first: bool
    last: bool

    def at(self, raw):
        return self.start + self.sign * (raw - self.lo)

    def role(self, raw):
        if raw == self.lo:
            return "start" if self.first else "AH"
        if raw == self.hi:
            return "end" if self.last else "BK"
        return "interior"


class Alignment:
    def __init__(self, data):
        fields(data, ("name", "unit", "interval", "length", "start", "direction", "equations"), "alignment")
        self.name = data["name"]
        self.unit = data["unit"]
        self.interval = data["interval"]
        if not isinstance(self.name, str) or not self.name.strip():
            raise InputError("name must be nonempty text")
        if self.unit not in ("ft", "m") or type(self.interval) is not int or self.interval not in (100, 1000):
            raise InputError("unit must be ft or m; interval must be integer 100 or 1000")
        self.length = number(data["length"])
        if self.length <= 0:
            raise InputError("alignment length must be positive")
        if not isinstance(data["equations"], list):
            raise InputError("equations must be an array")
        lo = 0
        start = station(data["start"], self.interval)
        sign = direction(data["direction"])
        self.sections = []
        for index, eq in enumerate(data["equations"], 1):
            context = f"equation {index}"
            fields(eq, ("raw", "back", "ahead", "direction"), context)
            try:
                hi = number(eq["raw"])
                if not lo < hi < self.length:
                    raise InputError("raw distances must increase strictly inside the route")
                back = station(eq["back"], self.interval)
                expected = start + sign * (hi - lo)
                if back != expected:
                    raise InputError(f"BK {eq['back']} conflicts with incoming {label(expected, self.interval)}")
                ahead = station(eq["ahead"], self.interval)
                next_sign = direction(eq["direction"])
            except InputError as exc:
                raise InputError(f"{context}: {exc}") from exc
            self.sections.append(Section(f"S{index:02}", lo, hi, start, sign, index == 1, False))
            lo, start, sign = hi, ahead, next_sign
        self.sections.append(Section(f"S{len(self.sections) + 1:02}", lo, self.length,
                                     start, sign, lo == 0, True))
        # A monotone section reaches its greatest magnitude at an endpoint.
        # Check both sides so every admitted forward label fits the inverse grammar.
        for segment in self.sections:
            limit = (MAX_BLOCK + 1) * self.interval * SCALE
            if max(abs(segment.start), abs(segment.at(segment.hi))) >= limit:
                raise InputError(f"{segment.id} exceeds the supported 16-digit station block")


    def selected(self, section):
        if not section:
            return self.sections
        for entry in self.sections:
            if entry.id == section:
                return (entry,)
        raise InputError(f"unknown section {section!r}")

    def witness(self, segment, raw):
        return {"section": segment.id, "side": segment.role(raw),
                "station": label(segment.at(raw), self.interval)}

    def forward(self, raw):
        if not 0 <= raw <= self.length:
            raise InputError(f"raw distance outside [0, {decimal(self.length)}] {self.unit}")
        return [self.witness(s, raw) for s in self.sections if s.lo <= raw <= s.hi]

    def inverse(self, marker, section=None):
        matches = {}
        for s in self.selected(section):
            raw = s.lo + s.sign * (marker - s.start)
            if s.lo <= raw <= s.hi:
                matches.setdefault(raw, []).append(self.witness(s, raw))
        return matches

    def run(self, kind, value, end="", section="", end_section=""):
        if kind != "distance" and (end or end_section):
            raise InputError("end and end_section apply only to distance")
        if kind == "forward":
            if section:
                raise InputError("forward returns all sides; omit section")
            raw = number(value)
            return [{"status": "found", "raw": decimal(raw), **w} for w in self.forward(raw)]
        if kind not in ("inverse", "distance"):
            raise InputError(f"unknown kind {kind!r}")
        starts = self.inverse(station(value, self.interval), section)
        if kind == "inverse":
            if not starts:
                return [{"status": "no_match", "station": label(station(value, self.interval), self.interval),
                         "section": section}]
            status = "ambiguous" if len(starts) > 1 else "unique"
            return [{"status": status, "raw": decimal(raw), **w}
                    for raw, witnesses in starts.items() for w in witnesses]
        ends = self.inverse(station(end, self.interval), end_section)
        if not starts or not ends:
            missing = "both" if not starts and not ends else "start" if not starts else "end"
            return [{"status": "no_match", "detail": f"{missing} endpoint has no match"}]
        status = "ambiguous" if len(starts) * len(ends) > 1 else "unique"
        return [{"status": status, "station": label(station(value, self.interval), self.interval),
                 "raw": decimal(a), "section": "|".join(w["section"] for w in aw),
                 "side": "|".join(w["side"] for w in aw),
                 "end_station": label(station(end, self.interval), self.interval),
                 "end_raw": decimal(b), "end_section": "|".join(w["section"] for w in bw),
                 "end_side": "|".join(w["side"] for w in bw),
                 "signed": decimal(b - a), "distance": decimal(abs(b - a))}
                for a, aw in starts.items() for b, bw in ends.items()]

    def coverage(self):
        """Sweep all closed label intervals; distinguish two sides from two physical places."""
        starts, ends = defaultdict(list), defaultdict(list)
        for i, segment in enumerate(self.sections):
            left, right = sorted((segment.start, segment.at(segment.hi)))
            starts[left].append(i)
            ends[right].append(i)
        events = sorted(starts.keys() | ends.keys())
        active = set()
        pieces = []
        boundary = {}

        def raw_for(i, marker):
            segment = self.sections[i]
            return segment.lo + segment.sign * (marker - segment.start)

        def add(lo, hi, left_closed, right_closed, groups):
            # The input domain has micro-unit resolution. Adjacent sections of
            # the partition can share a result even across a one-tick open span.
            if pieces and pieces[-1][4] == groups:
                pieces[-1][1] = hi
                pieces[-1][3] = right_closed
            else:
                pieces.append([lo, hi, left_closed, right_closed, groups])

        for n, marker in enumerate(events):
            active.update(starts.get(marker, ()))
            colocated = defaultdict(list)
            for i in sorted(active):
                colocated[raw_for(i, marker)].append(i)
            groups = tuple(tuple(sides) for sides in colocated.values())
            boundary[marker] = groups
            add(marker, marker, True, True, groups)
            active.difference_update(ends.get(marker, ()))
            if n + 1 < len(events) and events[n + 1] - marker > 1:
                add(marker, events[n + 1], False, False,
                    tuple((i,) for i in sorted(active)))

        def edge(marker):
            records = []
            for group in boundary[marker]:
                raw = raw_for(group[0], marker)
                records.append({"raw": decimal(raw),
                                "sides": [self.witness(self.sections[i], raw) for i in group]})
            return records

        ranges = []
        for lo, hi, left_closed, right_closed, groups in pieces:
            count = len(groups)
            row = {"from_station": label(lo, self.interval), "from_included": left_closed,
                   "to_station": label(hi, self.interval), "to_included": right_closed,
                   "status": "gap" if count == 0 else "unique" if count == 1 else "ambiguous",
                   "position_count": count, "witnesses": []}
            for group in groups:
                i = group[0]
                row["witnesses"].append({"sections": [self.sections[j].id for j in group],
                                         "raw_at_from": decimal(raw_for(i, lo)),
                                         "raw_at_to": decimal(raw_for(i, hi))})
            if not groups:
                row["boundary_matches"] = {"from": edge(lo), "to": edge(hi)}
            ranges.append(row)
        return ranges

    def describe(self):
        return [{"section": s.id, "from_raw": decimal(s.lo), "to_raw": decimal(s.hi),
                 "from_station": label(s.start, self.interval),
                 "to_station": label(s.at(s.hi), self.interval),
                 "direction": "inc" if s.sign == 1 else "dec"} for s in self.sections]


def load(path):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise InputError(f"duplicate JSON field {key!r}")
            obj[key] = value
        return obj

    with open(path, encoding="utf-8-sig") as stream:
        return Alignment(json.load(stream, object_pairs_hook=unique_keys))
