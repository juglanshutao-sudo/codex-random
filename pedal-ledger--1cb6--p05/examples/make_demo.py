"""Original short example. Event times in input rows are absolute ticks."""
from pathlib import Path
import struct


def vlq(value):
    result = [value & 127]
    while value >= 128:
        value >>= 7
        result.append(128 | (value & 127))
    return bytes(reversed(result))


def make_midi(tracks, ppqn=480):
    header = b"MThd" + struct.pack(">IHHH", 6, int(len(tracks) > 1), len(tracks), ppqn)
    chunks = []
    for track in tracks:
        previous = 0
        payload = bytearray()
        for tick, message in track:
            payload += vlq(tick - previous) + bytes.fromhex(message)
            previous = tick
        chunks.append(b"MTrk" + struct.pack(">I", len(payload)) + payload)
    return header + b"".join(chunks)


STUDY = [
    [(0, "ff510307a120"), (480, "ff51030f4240"), (1680, "ff2f00")],
    [(0, "903c50"), (120, "904042"), (240, "803c30"), (300, "4020"),
     (360, "903c55"), (600, "903c00"), (720, "904755"), (960, "804700"),
     (1200, "90454f"), (1500, "804500"), (1680, "ff2f00")],
    [(80, "b0407f"), (840, "403f"), (1440, "4040"), (1680, "ff2f00")],
    [(0, "913034"), (600, "813020"), (960, "913730"), (1320, "813720"), (1680, "ff2f00")],
]

BOUNDARY = [
    [(0, "903c50"), (240, "803c20"), (480, "ff2f00")],
    [(240, "b04040"), (480, "403f"), (480, "ff2f00")],
]

if __name__ == "__main__":
    Path(__file__).with_name("study.mid").write_bytes(make_midi(STUDY))
    Path(__file__).with_name("boundary.mid").write_bytes(make_midi(BOUNDARY))
