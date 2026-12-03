"""Standard MIDI File format 1 writer and a reader for the emitted SMF subset."""
from dataclasses import dataclass
from io import BytesIO
import struct

from composition import PPQN, TICKS_PER_SECOND


def vlq(n):
    parts = [n & 127]
    n >>= 7
    while n:
        parts.append((n & 127) | 128)
        n >>= 7
    return bytes(reversed(parts))


def meta(kind, data):
    return bytes([255, kind]) + vlq(len(data)) + data


def track(events, end):
    last = 0
    payload = bytearray()
    for tick, _, msg in sorted(events):
        payload.extend(vlq(tick - last) + msg)
        last = tick
    payload.extend(vlq(end - last) + meta(47, b""))
    return b"MTrk" + struct.pack(">I", len(payload)) + payload


def encode(score):
    end = round(score.end_second * TICKS_PER_SECOND)
    conductor = [(0, 0, meta(3, score.title.encode())),
                 (0, 1, meta(81, (500000).to_bytes(3, "big")))]
    for label, _, sec in score.anchors:
        conductor.append((round(sec * TICKS_PER_SECOND), 2, meta(6, label.encode())))
    chunks = [track(conductor, end)]
    for v in score.voices:
        ch = v.channel
        events = [(0, 0, meta(3, v.id.encode())), (0, 1, bytes([192 | ch, v.program])),
                  (0, 2, bytes([176 | ch, 10, v.pan]))]
        for e in v.events:
            events.extend([(round(e.on * TICKS_PER_SECOND), 4, bytes([144 | ch, e.note.pitch, e.note.velocity])),
                           (round(e.off * TICKS_PER_SECOND), 3, bytes([128 | ch, e.note.pitch, 0]))])
        chunks.append(track(events, end))
    return struct.pack(">4sIHHH", b"MThd", 6, 1, len(chunks), PPQN) + b"".join(chunks)


def read_exact(f, n):
    s = f.read(n)
    if len(s) != n:
        raise ValueError("truncated MIDI file")
    return s


def read_var(f):
    v = 0
    for _ in range(4):
        b = read_exact(f, 1)[0]
        v = (v << 7) | (b & 127)
        if b < 128:
            return v
    raise ValueError("invalid MIDI variable length value")


@dataclass(frozen=True)
class Played:
    channel: int
    pitch: int
    velocity: int
    start: int
    end: int


@dataclass
class Performance:
    tick_seconds: float
    notes: list
    controls: dict
    markers: list
    last_tick: int
    track_count: int


def decode(data):
    f = BytesIO(data)
    header, size, fmt, count, ppqn = struct.unpack(">4sIHHH", read_exact(f, 14))
    if (header, size, fmt) != (b"MThd", 6, 1) or not 1 <= ppqn < 32768:
        raise ValueError("expected a type-1 PPQN MIDI file")
    notes, controls, markers = [], {}, []
    tempo, last_tick = None, 0
    for track_index in range(count):
        if read_exact(f, 4) != b"MTrk":
            raise ValueError("missing MIDI track header")
        track_data = BytesIO(read_exact(f, int.from_bytes(read_exact(f, 4), "big")))
        tick, active = 0, {}
        while True:
            tick += read_var(track_data)
            status = read_exact(track_data, 1)[0]
            if status == 255:
                kind = read_exact(track_data, 1)[0]
                raw = read_exact(track_data, read_var(track_data))
                if kind == 47:
                    if raw or active or track_data.read(1):
                        raise ValueError("invalid MIDI track ending or missing note-off")
                    break
                if kind == 81:
                    if tempo is not None or tick != 0 or len(raw) != 3:
                        raise ValueError("expected one conductor tempo at tick zero")
                    tempo = int.from_bytes(raw, "big")
                if kind == 6:
                    markers.append((raw.decode(), tick))
                continue
            cmd, ch = status >> 4, status & 15
            if cmd == 12:
                controls[ch, "program"] = read_exact(track_data, 1)[0]
            elif cmd == 11:
                key, value = read_exact(track_data, 2)
                if key == 10:
                    controls[ch, "pan"] = value
            elif cmd in (8, 9):
                pitch, velocity = read_exact(track_data, 2)
                key = (ch, pitch)
                if cmd == 9 and velocity:
                    if key in active:
                        raise ValueError("overlapping note-on for held key")
                    active[key] = (tick, velocity)
                elif key in active:
                    start, strength = active.pop(key)
                    notes.append(Played(ch, pitch, strength, start, tick))
                else:
                    raise ValueError("unmatched note-off")
            else:
                raise ValueError(f"unexpected MIDI status {status:#x} in track {track_index}")
        last_tick = max(tick, last_tick)
    if not tempo or f.read(1):
        raise ValueError("missing tempo or extra MIDI bytes")
    return Performance(tempo / (1_000_000 * ppqn), notes, controls, markers, last_tick, count)
