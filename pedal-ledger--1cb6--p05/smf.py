"""Small, strict Standard MIDI File 0/1 event reader. No external packages."""
from dataclasses import dataclass
import struct


class MidiError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Event:
    tick: int
    track: int
    index: int
    offset: int
    kind: str
    data: tuple
    port: int = 0
    channel: int = 0

    @property
    def ref(self):
        return f"T{self.track}E{self.index}"


class Reader:
    def __init__(self, data, start=0, end=None):
        self.data = data
        self.pos = start
        self.end = len(data) if end is None else end

    def error(self, message):
        raise MidiError(f"byte {self.pos}: {message}")

    def take(self, count):
        end = self.pos + count
        if end > self.end:
            self.error("unexpected end of chunk")
        part = self.data[self.pos:end]
        self.pos = end
        return part

    def byte(self):
        return self.take(1)[0]

    def vlq(self):
        value = 0
        for _ in range(4):
            n = self.byte()
            value = value * 128 + (n & 127)
            if n < 128:
                return value
        self.error("variable-length quantity exceeds four bytes")


def track_events(reader, track):
    tick = index = port = 0
    running = None
    while reader.pos < reader.end:
        start = reader.pos
        tick += reader.vlq()
        byte = reader.byte()
        index += 1
        channel = 0
        kind, data = "", ()
        if byte == 255:
            running = None
            meta = reader.byte()
            payload = reader.take(reader.vlq())
            if meta == 0x2f:
                if payload or reader.pos != reader.end:
                    reader.error("End of Track must be empty and final")
                yield Event(tick, track, index, start, "eot", ())
                return
            if meta == 0x51:
                if len(payload) != 3 or int.from_bytes(payload, "big") == 0:
                    reader.error("invalid Set Tempo")
                kind, data = "tempo", (int.from_bytes(payload, "big"),)
            if meta == 0x21:
                if len(payload) != 1:
                    reader.error("invalid MIDI Port")
                port = payload[0]
        elif byte in (0xf0, 0xf7):
            running = None
            reader.take(reader.vlq())
        elif byte < 0xf0:
            if byte < 128:
                if running is None:
                    reader.error("missing running status")
                reader.pos -= 1
                status = running
            else:
                status = running = byte
            family = status >> 4
            channel = 1 + status % 16
            payload = reader.take(1 if family in (12, 13) else 2)
            if any(n >= 128 for n in payload):
                reader.error("invalid channel message data byte")
            if family in (8, 9):
                kind = "on" if family == 9 and payload[1] else "off"
                data = (*payload, status)
            if family == 11:
                kind, data = "cc", tuple(payload)
        else:
            reader.error("unsupported system status in SMF track")
        if kind:
            yield Event(tick, track, index, start, kind, data, port, channel)
    reader.error(f"track {track} missing End of Track")


def parse(data):
    reader = Reader(data)
    if reader.take(4) != b"MThd":
        reader.error("expected Standard MIDI File header MThd")
    header = reader.take(int.from_bytes(reader.take(4), "big"))
    if len(header) < 6:
        reader.error("short header")
    form, count, ppqn = struct.unpack(">HHH", header[:6])
    if form not in (0, 1) or not count or (form == 0 and count != 1):
        reader.error("expected format 0/1 with valid track count")
    if not ppqn or ppqn & 0x8000:
        reader.error("requires metrical (PPQN) time division")
    events = []
    track = 0
    while reader.pos < reader.end:
        name = reader.take(4)
        size = int.from_bytes(reader.take(4), "big")
        end = reader.pos + size
        if end > reader.end:
            reader.error("declared chunk length exceeds file")
        if name == b"MTrk":
            track += 1
            events.extend(track_events(Reader(data, reader.pos, end), track))
        reader.pos = end
    if track != count:
        reader.error(f"expected {count} tracks, found {track}")
    events.sort(key=lambda e: (e.tick, e.track, e.index))
    return form, ppqn, count, events
