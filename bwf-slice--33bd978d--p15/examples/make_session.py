"""Rebuild the bundled marked BWF from three redistributable desktop sounds."""
from pathlib import Path
import struct
import subprocess
import sys


RATE = 96000
REFERENCE = (1 << 32) - 32000
ITEMS = (("Bell", "bell"), ("Camera shutter", "camera-shutter"), ("Empty bin", "trash-empty"))


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + bytes(len(data) % 2)


def build(root):
    audio = []
    cue_points = []
    labels = []
    offset = 0
    for number, (label, name) in enumerate(ITEMS, 1):
        sound = root / (name + ".oga")
        clip = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(sound), "-ac", "1", "-ar", str(RATE),
            "-f", "s16le", "-",
        ])
        cue_points.append(struct.pack("<II4sIII", number, offset, b"data", 0, 0, offset))
        labels.append(chunk(b"labl", struct.pack("<I", number) + label.encode() + b"\0"))
        audio.append(clip)
        offset += len(clip) // 2
    bext = bytearray(602)
    bext[:16] = b"Foley check reel"
    bext[256:268] = b"Sound desk 1"
    bext[320:338] = b"2026-12-0112:25:39"
    struct.pack_into("<Q", bext, 338, REFERENCE)
    fmt = struct.pack("<HHIIHH", 1, 1, RATE, 2 * RATE, 2, 16)
    payload = b"WAVE" + chunk(b"bext", bytes(bext)) + chunk(b"fmt ", fmt)
    payload += chunk(b"data", b"".join(audio))
    payload += chunk(b"cue ", struct.pack("<I", len(cue_points)) + b"".join(cue_points))
    payload += chunk(b"LIST", b"adtl" + b"".join(labels))
    return b"RIFF" + struct.pack("<I", len(payload)) + payload


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as target:
        target.write(build(Path("/usr/share/sounds/freedesktop/stereo")))
