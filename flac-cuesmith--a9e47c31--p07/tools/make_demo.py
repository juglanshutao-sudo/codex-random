"""Generate an original two-track calibration sound and insert its native cue block."""
import array
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

RATE = 44100
TOTAL = RATE * 4
ROOT = Path(__file__).resolve().parents[1]


def track(number, offset, indexes, isrc=b"", flags=0):
    header = struct.pack(">QB12sB13xB", offset, number, isrc, flags, len(indexes))
    return header + b"".join(struct.pack(">QB3x", relative, index) for index, relative in indexes)


def cueblock():
    header = struct.pack(">128sQB258xB", b"1234567890123", RATE * 2, 0x80, 3)
    return (header + track(1, 0, [(0, 0), (1, 5880)], b"ZZZZZ2600001")
            + track(2, 88200, [(0, 0), (1, 11760), (2, 23520)], b"ZZZZZ2600002")
            + track(170, TOTAL, []))


def build(path):
    pcm = array.array("h")
    for i in range(TOTAL):
        frequency = 220 if i < 88200 else 330
        beat = (i % 11025) / 11025
        sample = round(2400 * (1 - beat) ** 3 * math.sin(2 * math.pi * frequency * i / RATE))
        pcm.extend((sample, sample))
    if sys.byteorder != "little":
        pcm.byteswap()
    with tempfile.TemporaryDirectory() as folder:
        encoded = Path(folder) / "sound.flac"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "2",
                        "-i", "pipe:0", "-c:a", "flac", "-bitexact", str(encoded)],
                       input=pcm.tobytes(), check=True)
        data = encoded.read_bytes()
    # Insert after STREAMINFO; transfer its last-block bit if necessary.
    end = 8 + int.from_bytes(data[5:8], "big")
    body = cueblock()
    result = data[:4] + bytes([data[4] & 127]) + data[5:end]
    result += bytes([(data[4] & 128) | 5]) + len(body).to_bytes(3, "big") + body + data[end:]
    path.write_bytes(result)


if __name__ == "__main__":
    build(ROOT / "examples" / "two-pulses.flac")
