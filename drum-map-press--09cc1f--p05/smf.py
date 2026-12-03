"""Read SMF into immutable events pointing at the original byte stream."""
from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
import struct


class InvalidMidi(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Event:
    tick: int
    index: int
    status: int
    data: bytes
    offset: int
    port: int
    meta: int = -1

    @property
    def note(self):
        return self.status >> 4 in (8, 9)

    @property
    def keyed(self):
        return self.note or self.status >> 4 == 10

    @property
    def on(self):
        return self.status >> 4 == 9 and self.data[1] > 0


def vlq(buf, pos, end):
    value = 0
    for _ in range(4):
        if pos == end:
            raise InvalidMidi("truncated variable-length quantity")
        byte = buf[pos]
        pos += 1
        value = (value << 7) | (byte & 127)
        if byte < 128:
            return value, pos
    raise InvalidMidi("variable-length quantity exceeds four bytes")


def track_events(buf, pos, end):
    tick = port = 0
    running = None
    events = []
    while pos < end:
        delta, pos = vlq(buf, pos, end)
        tick += delta
        if pos == end:
            raise InvalidMidi("missing status or event data")
        status = buf[pos]
        if status < 128:
            if running is None:
                raise InvalidMidi("running status without a channel message")
            status = running
        else:
            pos += 1
        meta = -1
        if 0x80 <= status <= 0xEF:
            running = status
            length = 1 if status >> 4 in (12, 13) else 2
        elif status in (0xF0, 0xF7, 0xFF):
            running = None
            if status == 0xFF:
                if pos == end:
                    raise InvalidMidi("missing meta type")
                meta = buf[pos]
                pos += 1
            length, pos = vlq(buf, pos, end)
        else:
            raise InvalidMidi(f"unsupported event status {status:#x}")
        if end - pos < length:
            raise InvalidMidi("event exceeds track length")
        data = buf[pos:pos + length]
        if status < 0xF0 and any(v > 127 for v in data):
            raise InvalidMidi("status byte found inside channel-event data")
        ev = Event(tick, len(events) + 1, status, data, pos, port, meta)
        events.append(ev)
        pos += length
        if meta == 0x21:
            if length != 1:
                raise InvalidMidi("MIDI port must have one byte")
            port = data[0]
        if meta == 0x58 and (length != 4 or data[0] == 0 or data[3] == 0):
            raise InvalidMidi("invalid time signature")
        if meta == 0x51 and (length != 3 or not int.from_bytes(data, "big")):
            raise InvalidMidi("invalid tempo")
        if meta == 0x2F:
            if length or pos != end:
                raise InvalidMidi("invalid or premature end-of-track")
            return events
    raise InvalidMidi("missing end-of-track")


def parse(buf):
    if len(buf) < 14 or buf[:4] != b"MThd":
        raise InvalidMidi("expected MThd header")
    size, fmt, track_count, ppqn = struct.unpack_from(">IHHH", buf, 4)
    if size < 6 or size > len(buf) - 8:
        raise InvalidMidi("invalid header length")
    if fmt not in (0, 1) or not track_count or (fmt == 0 and track_count != 1):
        raise InvalidMidi("expected SMF type 0/1 with valid track count")
    if not ppqn or ppqn & 0x8000:
        raise InvalidMidi("only PPQN time division is supported")
    pos = 8 + size
    tracks = []
    while pos < len(buf):
        if len(buf) - pos < 8:
            raise InvalidMidi("truncated chunk header")
        kind = buf[pos:pos + 4]
        size = int.from_bytes(buf[pos + 4:pos + 8], "big")
        pos += 8
        end = pos + size
        if end > len(buf):
            raise InvalidMidi("truncated chunk")
        if kind == b"MTrk":
            try:
                tracks.append(track_events(buf, pos, end))
            except InvalidMidi as exc:
                raise InvalidMidi(f"track {len(tracks) + 1}: {exc}") from exc
        pos = end
    if len(tracks) != track_count:
        raise InvalidMidi("header track count does not match MTrk chunks")
    return fmt, ppqn, tracks


class Meter:
    """Format-1 conductor is track 1; an off-grid meter change opens a bar."""
    def __init__(self, ppqn, conductor):
        self.starts = [0]
        self.segments = [(1, 4, Fraction(ppqn))]
        for event in conductor:
            if event.meta != 0x58:
                continue
            bar, beats, unit = self.segments[-1]
            elapsed = event.tick - self.starts[-1]
            bar += -(-elapsed // (beats * unit))
            n, d, _, b = event.data
            seg = (bar, n, Fraction(ppqn * 32, (1 << d) * b))
            if event.tick == self.starts[-1]:
                self.segments[-1] = seg
            else:
                self.starts.append(event.tick)
                self.segments.append(seg)

    def at(self, tick):
        i = bisect_right(self.starts, tick) - 1
        base, beats, unit = self.segments[i]
        beat, rest = divmod(tick - self.starts[i], unit)
        bars, beat = divmod(beat, beats)
        return f"{base + bars}:{beat + 1}+{rest}"
