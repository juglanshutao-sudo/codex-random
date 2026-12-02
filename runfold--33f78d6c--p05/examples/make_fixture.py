"""Build the original interview-reel fixture using integer PCM and RIFF directly."""
from pathlib import Path
import struct
import sys


def chunk(tag, payload, pad=b"\x00"):
    return tag + struct.pack("<I", len(payload)) + payload + (pad if len(payload) % 2 else b"")


def fixture():
    rate = 8000
    # Four seconds of deterministic triangular signals, distinct on left and right.
    frames = bytearray()
    for i in range(4 * rate):
        left = (abs(i % 80 - 40) - 20) * 48
        right = (abs(i % 50 - 25) - 12) * 40
        frames.extend(struct.pack("<hh", left, right))
    fmt = chunk(b"fmt ", struct.pack("<HHIIHH", 1, 2, rate, rate * 4, 4, 16))
    points = [(7, 0), (12, 8000), (44, 24000)]
    cue = chunk(b"cue ", struct.pack("<I", len(points)) + b"".join(
        struct.pack("<II4sIII", cid, frame, b"data", 0, 0, frame) for cid, frame in points))
    notes = chunk(b"note", struct.pack("<I", 12) + b"card 08\0")
    region = chunk(b"ltxt", struct.pack("<II4sHHHH", 12, 2000, b"rgn ", 0, 0, 0, 0))
    labels = chunk(b"labl", struct.pack("<I", 7) + b"Roll in\0")
    labels += chunk(b"labl", struct.pack("<I", 12) + b"First question\0", b"\xe3")
    info = chunk(b"LIST", b"INFO" + chunk(b"INAM", b"Interview reel 04\0"))
    return chunk(b"RIFF", b"WAVE" + fmt + chunk(b"JUNK", b"odd", b"\xa5") +
                 chunk(b"data", frames) + info + cue +
                 chunk(b"LIST", b"adtl" + labels + notes + region) + chunk(b"vEnd", b"v01", b"\xf2"))


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as out:
        out.write(fixture())
