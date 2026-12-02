"""Read only the SMF fields needed for a cue sheet, while walking all events."""
from bisect import bisect_right
from dataclasses import dataclass, field
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from timebase import ClockError

MAX_SIZE = 32 * 1024 ** 2


class Reader:
    def __init__(self, data, pos=0, stop=None, context="header"):
        self.data = data
        self.pos = pos
        self.stop = len(data) if stop is None else stop
        self.context = context

    def error(self, message):
        return ClockError(f"{self.context}, byte {self.pos}: {message}")

    def take(self, count):
        end = self.pos + count
        if end > self.stop:
            raise self.error(f"truncated field (needs {count} bytes)")
        start, self.pos = self.pos, end
        return self.data[start:end]

    def number(self, count):
        return int.from_bytes(self.take(count), "big")

    def vlq(self):
        value = 0
        for _ in range(4):
            b = self.number(1)
            value = (value << 7) | (b & 127)
            if b < 128:
                return value
        raise self.error("VLQ exceeds 4 bytes")


@dataclass
class Track:
    name: str = ""
    end: int = 0
    events: int = 0
    tempos: list = field(default_factory=list)
    cues: list = field(default_factory=list)


def read_track(r, track_number, encoding):
    track = Track()
    tick, running = 0, None
    while r.pos < r.stop:
        offset = r.pos
        tick += r.vlq()
        status = r.number(1)
        track.events += 1
        if status < 0x80:
            if running is None:
                raise r.error("missing channel running status")
            status = running
            r.pos -= 1
        if 0x80 <= status < 0xf0:
            running = status
            length = 1 if status >> 4 in (0xc, 0xd) else 2
            if any(x >= 128 for x in r.take(length)):
                raise r.error("invalid channel data byte")
            continue
        running = None
        if status in (0xf0, 0xf7):
            r.take(r.vlq())
            continue
        if status != 0xff:
            raise r.error(f"unsupported system status {status:#04x}")
        tag = r.number(1)
        if tag >= 128:
            raise r.error("invalid meta type")
        payload = r.take(r.vlq())
        if tag == 0x2f:
            if payload or r.pos != r.stop:
                raise r.error("End of Track must be empty and final")
            track.end = tick
            return track
        if tag == 0x54:
            raise r.error("embedded SMPTE Offset requires resolving the reel origin before export")
        if tag == 0x51:
            tempo = int.from_bytes(payload, "big") if len(payload) == 3 else 0
            if not tempo:
                raise r.error("tempo requires 3 bytes and a positive value")
            track.tempos.append((tick, tempo))
        if tag in (3, 6, 7):
            try:
                value = bytes(payload).decode(encoding)
            except UnicodeDecodeError as exc:
                raise r.error(f"text is not {encoding}; choose --encoding to match source") from exc
            if tag == 3:
                if not track.name:
                    track.name = value
            else:
                track.cues.append(dict(track=track_number, event=track.events, byte=offset, tick=tick,
                                       kind="marker" if tag == 6 else "cue", text=value,
                                       text_hex=bytes(payload).hex()))
    raise r.error("missing End of Track")


class Timeline:
    def __init__(self, division, tracks):
        self.starts = [0]
        self.seconds = [Fraction(0)]
        self.slopes = []
        self.tempo_events = []
        if division >= 0x8000:
            code, sub = (division >> 8) - 256, division & 255
            rates = {-24:Fraction(24), -25:Fraction(25), -29:Fraction(30000, 1001), -30:Fraction(30)}
            if code not in rates or not sub:
                raise ClockError("invalid SMPTE division (fps code or ticks per frame)")
            self.basis = dict(mode="SMPTE", fps=str(rates[code]), ticks_per_frame=sub)
            self.slopes = [1 / (rates[code] * sub)]
            for i, track in enumerate(tracks, 1):
                self.tempo_events.extend(dict(track=i, tick=t, us_per_quarter=v) for t, v in track.tempos)
            return
        if division == 0:
            raise ClockError("zero PPQN")
        self.basis = dict(mode="PPQN", ticks_per_quarter=division)
        if any(track.tempos for track in tracks[1:]):
            raise ClockError("Type 1 PPQN tempo event outside conductor track 1")
        self.slopes = [Fraction(500000, division * 1000000)]
        for tick, tempo in tracks[0].tempos:
            self.tempo_events.append(dict(track=1, tick=tick, us_per_quarter=tempo))
            slope = Fraction(tempo, division * 1000000)
            if tick == self.starts[-1]:
                self.slopes[-1] = slope
            else:
                self.seconds.append(self.at(tick))
                self.starts.append(tick)
                self.slopes.append(slope)

    def at(self, tick):
        i = bisect_right(self.starts, tick) - 1
        return self.seconds[i] + (tick - self.starts[i]) * self.slopes[i]

    def inverse(self, seconds):
        i = bisect_right(self.seconds, seconds) - 1
        return self.starts[i] + (seconds - self.seconds[i]) / self.slopes[i]


def load(path, encoding):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_SIZE + 1)
    if len(raw) > MAX_SIZE:
        raise ClockError("input exceeds 32 MiB")
    r = Reader(memoryview(raw))
    if r.take(4) != b"MThd":
        raise r.error("expected MThd header")
    length = r.number(4)
    if length < 6:
        raise r.error("short SMF header")
    kind, count, division = r.number(2), r.number(2), r.number(2)
    r.take(length - 6)
    if kind not in (0, 1) or not count or (kind == 0 and count != 1):
        raise r.error("expected Type 0 (one track) or synchronous Type 1")
    tracks = []
    while r.pos < r.stop:
        chunk, length = bytes(r.take(4)), r.number(4)
        start = r.pos
        r.take(length)
        if chunk != b"MTrk":
            continue  # Unknown, length-delimited chunks per SMF.
        number = len(tracks) + 1
        if number > count:
            raise r.error("track count exceeds header")
        tracks.append(read_track(Reader(r.data, start, r.pos, f"track {number}"), number, encoding))
    if len(tracks) != count:
        raise r.error("track count differs from header")
    info = dict(sha256=sha256(raw).hexdigest(), smf_type=kind, encoding=encoding,
                end_tick=max(t.end for t in tracks),
                tracks=[dict(track=i, name=t.name, end_tick=t.end, events=t.events)
                        for i, t in enumerate(tracks, 1)])
    return info, tracks, Timeline(division, tracks)
