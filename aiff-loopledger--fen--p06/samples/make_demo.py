"""Create an original stereo bell patch with sustain and release loops."""
import math
import struct
from pathlib import Path

RATE = 16000
FRAMES = 24000
MARKS = [(22, 14800, "Tail"), (7, 4000, "Held"), (36, 22000, "Out"), (19, 12000, "Turn")]


def chunk(tag, body):
    return tag + struct.pack(">I", len(body)) + body + bytes(len(body) % 2)


def marker(mid, frame, name):
    raw = name.encode("mac_roman")
    return struct.pack(">hIB", mid, frame, len(raw)) + raw + bytes((len(raw) + 1) % 2)


def instrument(sustain=(1, 7, 19), release=(2, 22, 36)):
    return struct.pack(">6bh6h", 57, -3, 36, 84, 1, 127, -2, *sustain, *release)


def build(pcm, frames, markers=MARKS, inst=None, channels=2, bits=16, rate=RATE):
    power = rate.bit_length() - 1
    comm = struct.pack(">hIhHQ", channels, frames, bits, 16383 + power, rate << (63 - power))
    mark = struct.pack(">H", len(markers)) + b"".join(marker(*m) for m in markers)
    ssnd = struct.pack(">II", 3, 0) + b"pad" + pcm
    body = b"AIFF" + chunk(b"COMM", comm) + chunk(b"ANNO", b"Original bell") + chunk(b"SSND", ssnd)
    body += chunk(b"INST", instrument() if inst is None else inst) + chunk(b"MARK", mark)
    return chunk(b"FORM", body)


def bell():
    pcm = bytearray()
    for frame in range(FRAMES):
        t = frame / RATE
        envelope = min(1, t * 100) * math.exp(-1.4 * t)
        for side in (0.0, 0.24):
            carrier = math.sin(math.tau * 220 * t + side + 1.6 * math.exp(-4*t) * math.sin(math.tau * 331 * t))
            overtone = math.sin(math.tau * 660 * t + side) * 0.12
            pcm.extend(struct.pack(">h", round(17000 * envelope * (carrier + overtone))))
    return bytes(pcm)


if __name__ == "__main__":
    path = Path(__file__).with_name("bell.aiff")
    path.write_bytes(build(bell(), FRAMES))
    print(path.name, FRAMES, "stereo frames")
