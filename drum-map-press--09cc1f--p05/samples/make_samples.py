"""Compose the CC0 sample using only documented SMF bytes; deterministic."""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent


def number(n):
    result = [n & 127]
    while n > 127:
        n >>= 7
        result.insert(0, 128 + (n & 127))
    return bytes(result)


def track(events):
    prev = 0
    raw = bytearray()
    for tick, data in events:
        raw.extend(number(tick - prev) + bytes(data))
        prev = tick
    return b"MTrk" + struct.pack(">I", len(raw)) + raw


def score(overlap=False, reverse=False, expressive=False):
    melody = [(0, b"\xff\x03\x05Guide"), (0, b"\xff\x51\x03\x07\xa1\x20"),
              (0, b"\xff\x58\x04\x04\x02\x18\x08"), (0, [0xC0, 11])]
    for i, note in enumerate((60, 67, 64, 65, 62, 69, 67, 60)):
        melody.extend([(240*i, [0x90, note, 70]), (240*i+180, [0x80, note, 45])])
    if expressive:
        melody += [(1760, [0xA0, 60, 41]), (1898, [0xA9, 13, 28])]
        melody.sort(key=lambda item: item[0])
    melody += [(1920, b"\xff\x58\x04\x03\x02\x18\x08"), (1920, b"\xff\x2f\x00")]
    drums = [(0, b"\xff\x03\x06Studio"), (0, [0xB9, 7, 98]),
             (0, [0x99, 24, 105]), (0, [42, 84]), (65, [24, 0])]
    # Order within a tick matters. All channel-10 note data here use running status.
    if overlap:
        drums += [(92, [44, 94]), (120, [42, 0])]
    elif reverse:
        drums += [(120, [44, 94]), (120, [42, 0])]
    else:
        drums += [(120, [42, 0]), (120, [44, 94])]
    drums += [(180, [44, 0])]
    for i in range(2, 16):
        tick = i * 120
        hits = [(42, 78 if i % 2 else 90)]
        if i % 4 == 0:
            hits.append((24, 107))
        if i % 4 == 2:
            hits.append((26, 99))
        drums += [(tick, [key, vel]) for key, vel in hits]
        drums += [(tick + 60, [key, 0]) for key, vel in hits]
    drums += [(1890, [0x99, 26, 72])]
    if expressive:
        drums += [(1895, [0xA9, 26, 69]), (1897, [26, 45]), (1900, [0xA6, 55, 60])]
    drums += [(1910, [0x89, 26, 40]), (1920, b"\xff\x2f\x00")]
    return struct.pack(">4sIHHH", b"MThd", 6, 1, 2, 480) + track(melody) + track(drums)


if __name__ == "__main__":
    pressure = struct.pack(">4sIHHH", b"MThd", 6, 0, 1, 96) + track([
        (0, [0x99,24,85]), (5, [0xA9,24,69]), (10, [0x89,24,0]), (10, b"\xff\x2f\x00")])
    for name, data in [("pressure.mid", pressure), ("adjacent.mid", score()), ("overlap.mid", score(overlap=True)),
                       ("retrigger.mid", score(reverse=True)), ("session.mid", score(overlap=True, expressive=True))]:
        (ROOT / name).write_bytes(data)
