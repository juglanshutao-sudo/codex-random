"""Build an exact tempo index for synchronous, quarter-note-based MIDI files."""
from bisect import bisect_right
from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import groupby
from math import ceil, floor


class MidiError(ValueError):
    """Invalid MIDI data or a coordinate outside the requested map."""


@dataclass(frozen=True)
class Event:
    tick: int
    tempo: int
    track: int
    event: int
    offset: int


@dataclass(frozen=True)
class Segment:
    tick: int
    units: int  # numerator of start time in microseconds over division
    tempo: int
    winner: Event | None
    events: tuple


class TempoMap:
    def __init__(self, division, events, end_tick, conflict="error", *, fmt=1, tempo_tracks="all"):
        if not 1 <= division <= 0x7fff or end_tick < 0:
            raise MidiError("invalid PPQN or track end")
        if conflict not in ("error", "first", "last"):
            raise MidiError("unknown conflict policy")
        if tempo_tracks not in ("all", "conductor"):
            raise MidiError("unknown tempo track policy")
        events = list(events)
        self.fmt = fmt
        self.tempo_tracks = tempo_tracks
        self.off_conductor = [e for e in events if fmt == 1 and e.track > 0]
        if tempo_tracks == "conductor":
            events = [e for e in events if e.track == 0]
        self.division = division
        self.end_tick = end_tick
        self.segments = [Segment(0, 0, 500000, None, ())]
        ordered = sorted(events, key=lambda e: (e.tick, e.track, e.event))
        for tick, group in groupby(ordered, key=lambda e: e.tick):
            candidates = tuple(group)
            if tick < 0 or tick > end_tick or any(not 1 <= e.tempo <= 0xffffff for e in candidates):
                raise MidiError("invalid tempo event")
            if conflict == "error" and len({e.tempo for e in candidates}) > 1:
                choices = ", ".join(f"track {e.track} event {e.event} @ {e.offset}: {e.tempo}"
                                    for e in candidates)
                raise MidiError(f"tempo conflict at tick {tick}: {choices}; select --conflict first or last")
            chosen = candidates[-1] if conflict == "last" else candidates[0]
            previous = self.segments[-1]
            units = previous.units + (tick - previous.tick) * previous.tempo
            if tick == 0:
                self.segments.pop()
            self.segments.append(Segment(tick, units, chosen.tempo, chosen, candidates))
        self.ticks = [s.tick for s in self.segments]
        self.units = [s.units for s in self.segments]
        self.end_us = self.time_at(end_tick)

    def segment_at(self, tick):
        if not 0 <= tick <= self.end_tick:
            raise MidiError(f"tick outside [0, {self.end_tick}]")
        return self.segments[bisect_right(self.ticks, tick) - 1]

    def time_at(self, tick):
        segment = self.segment_at(tick)
        return Fraction(segment.units + (tick - segment.tick) * segment.tempo, self.division)

    def tick_at(self, us):
        if not 0 <= us <= self.end_us:
            raise MidiError(f"time outside [0, {self.end_us}] microseconds")
        units = us * self.division
        segment = self.segments[bisect_right(self.units, units) - 1]
        return segment.tick + Fraction(units - segment.units, segment.tempo)

    def locate(self, us, rounding):
        exact = self.tick_at(us)
        if rounding == "floor":
            tick = floor(exact)
        elif rounding == "ceil":
            tick = ceil(exact)
        elif rounding == "nearest":
            tick = floor(exact + Fraction(1, 2))
        else:
            raise MidiError("unknown rounding policy")
        actual = self.time_at(tick)
        return {"requested_us": str(us), "exact_tick": str(exact), "tick": tick,
                "actual_us": str(actual), "residual_us": str(actual - us),
                "quarter_notes": str(Fraction(tick, self.division)),
                "requested_segment_tick": self.segment_at(exact).tick,
                "rounded_segment_tick": self.segment_at(tick).tick}

    def ambiguity(self):
        """Index globally attainable earliest and latest time at every tick."""
        return Ambiguity(self)

    def rows(self):
        for seg in self.segments:
            yield {"tick": seg.tick, "start_us": str(Fraction(seg.units, self.division)),
                   "us_per_quarter": seg.tempo,
                   "source": asdict(seg.winner) if seg.winner else None,
                   "events": [asdict(e) for e in seg.events],
                   "conflict": len({e.tempo for e in seg.events}) > 1}


class Ambiguity:
    def __init__(self, model):
        # Each nonnegative segment length multiplies one independent tempo choice.
        groups = [seg.events for seg in model.segments if seg.events]
        def extreme(select):
            events = [select(group, key=lambda e: e.tempo) for group in groups]
            return TempoMap(model.division, events, model.end_tick, fmt=model.fmt)
        self.fast = extreme(min)
        self.slow = extreme(max)

    def times(self, tick):
        return {"earliest_us": str(self.fast.time_at(tick)),
                "latest_us": str(self.slow.time_at(tick))}

    def ticks(self, us):
        if us < 0 or us > self.slow.end_us:
            return {"coverage": "none", "earliest_tick": None, "latest_tick": None}
        earliest = str(self.slow.tick_at(us))
        if us > self.fast.end_us:
            return {"coverage": "some", "earliest_tick": earliest, "latest_tick": None}
        return {"coverage": "all", "earliest_tick": earliest,
                "latest_tick": str(self.fast.tick_at(us))}


class Cursor:
    """An absolute-position cursor bounded by a single SMF chunk."""
    def __init__(self, data, start=0, limit=None, context="file"):
        self.data = data
        self.pos = start
        self.limit = len(data) if limit is None else limit
        self.context = context

    def fail(self, message):
        raise MidiError(f"{self.context}, byte {self.pos}: {message}")

    def take(self, n):
        if n > self.limit - self.pos:
            self.fail(f"truncated field, need {n} bytes")
        start = self.pos
        self.pos += n
        return self.data[start:self.pos]

    def byte(self):
        return self.take(1)[0]

    def vlq(self):
        value = 0
        for _ in range(4):
            b = self.byte()
            value = (value << 7) | (b & 127)
            if b < 128:
                return value
        self.fail("variable-length quantity exceeds four bytes")

    def chunk(self, context):
        kind = bytes(self.take(4))
        size = int.from_bytes(self.take(4), "big")
        start = self.pos
        self.take(size)
        return kind, Cursor(self.data, start, self.pos, context)


def read_track(c, number, events):
    tick = index = 0
    running = None
    while c.pos < c.limit:
        tick += c.vlq()
        offset = c.pos
        status = c.byte()
        if status < 0x80:
            if running is None:
                c.fail("data byte without running channel status")
            c.pos -= 1
            status = running
        if status < 0xf0:
            running = status
            width = 1 if status >> 4 in (0xc, 0xd) else 2
            if any(b >= 128 for b in c.take(width)):
                c.fail("status byte inside channel message data")
        elif status in (0xf0, 0xf7):
            running = None
            c.take(c.vlq())
        elif status == 0xff:
            running = None
            kind = c.byte()
            if kind >= 128:
                c.fail("invalid meta-event type")
            body = c.take(c.vlq())
            if kind == 0x51:
                if len(body) != 3 or not (period := int.from_bytes(body, "big")):
                    c.fail("tempo must contain a nonzero 24-bit period")
                events.append(Event(tick, period, number, index, offset))
            if kind == 0x2f:
                if body or c.pos != c.limit:
                    c.fail("end of track must be empty and final")
                return tick
        else:
            c.fail(f"unsupported SMF status 0x{status:02x}")
        index += 1
    c.fail("missing end of track")


def parse(data, conflict="error", tempo_tracks="all"):
    cursor = Cursor(memoryview(data))
    name, header = cursor.chunk("header")
    if name != b"MThd":
        cursor.fail("expected MThd header")
    fmt = int.from_bytes(header.take(2), "big")
    count = int.from_bytes(header.take(2), "big")
    division = int.from_bytes(header.take(2), "big")
    if fmt not in (0, 1):
        header.fail(f"SMF type {fmt} has no supported synchronous tempo map")
    if count == 0 or (fmt == 0 and count != 1):
        header.fail(f"invalid track count {count} for type {fmt}")
    if division & 0x8000:
        header.fail("SMPTE time division is unsupported")
    if not division:
        header.fail("PPQN must be positive")
    events = []
    track_count = end_tick = 0
    while cursor.pos < cursor.limit:
        name, track = cursor.chunk(f"track {track_count}")
        if name == b"MThd":
            track.fail("duplicate header")
        if name == b"MTrk":
            if track_count == count:
                track.fail("extra track beyond header count")
            end_tick = max(end_tick, read_track(track, track_count, events))
            track_count += 1
    if track_count != count:
        cursor.fail(f"expected {count} tracks, found {track_count}")
    return TempoMap(division, events, end_tick, conflict, fmt=fmt, tempo_tracks=tempo_tracks)
