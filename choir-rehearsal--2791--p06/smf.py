"""Encode format-0 Standard MIDI Files using exact quarter-note positions."""
import math
import struct
from fractions import Fraction


def resolution(times):
    minimum = 1
    for value in times:
        minimum = math.lcm(minimum, value.denominator)
        if minimum > 32767:
            raise ValueError("Rhythm needs more precision than the supported SMF division")
    preferred = math.lcm(480, minimum)
    return preferred if preferred <= 32767 else minimum


def variable(value):
    if not 0 <= value <= 0x0fffffff:
        raise ValueError("MIDI delta-time or event length exceeds the four-byte limit")
    result = bytearray([value & 127])
    value >>= 7
    while value:
        result.append(128 | (value & 127))
        value >>= 7
    return bytes(reversed(result))


def meta(kind, payload):
    return bytes([255, kind]) + variable(len(payload)) + payload


def micros(bpm):
    value = round(Fraction(60000000) / bpm)
    if not 1 <= value <= 0xffffff:
        raise ValueError(f"Tempo {bpm} is outside the SMF range")
    return value


def encode(notes, tempos, markers, duration, ppq, label):
    events = [(0, 0, meta(3, label.encode("utf-8")))]
    for beat, tempo in tempos.items():
        events.append((beat, 1, meta(81, micros(tempo).to_bytes(3, "big"))))
    for beat, names in markers.items():
        for name in names:
            events.append((beat, 2, meta(6, name.encode("utf-8"))))
    for note in notes:
        events.append((note.start, 4, bytes([144, note.pitch, 85])))
        events.append((note.end, 3, bytes([128, note.pitch, 0])))
    events.append((duration, 5, meta(47, b"")))
    previous = 0
    track = bytearray()
    for position, _, payload in sorted(events):
        tick = int(position * ppq)
        track.extend(variable(tick - previous))
        track.extend(payload)
        previous = tick
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, ppq) + b"MTrk" + struct.pack(">I", len(track)) + track
