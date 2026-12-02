"""Write original, deterministic SMF examples beside this script."""
import struct
from pathlib import Path


def chunk(name, body):
    return name + len(body).to_bytes(4, "big") + body


def vlq(n):
    out = [n & 127]
    while n >= 128:
        n >>= 7
        out.append(128 | (n & 127))
    return bytes(reversed(out))


def build(conflict=False):
    def tempo(delta, period):
        return vlq(delta) + b"\xff\x51\x03" + period.to_bytes(3, "big")

    end = b"\xff\x2f\x00"
    # One default quarter, one slower quarter, then an odd tempo for exact fractions.
    conductor = tempo(480, 750000) + tempo(480, 333333) + vlq(480) + end
    notes = bytearray()
    previous = 0
    for tick in [0, 1, 479, 480, 481, 959, 960, 961, 1439, 1440]:
        notes += vlq(tick - previous) + bytes([0x90, 60, 90 if tick % 2 else 0])
        previous = tick
        if conflict and tick == 480:
            notes += tempo(0, 600000)
    notes += b"\x00" + end
    return (chunk(b"MThd", struct.pack(">HHH", 1, 2, 480))
            + chunk(b"MTrk", conductor) + chunk(b"MTrk", notes))


if __name__ == "__main__":
    for conflict, name in [(False, "cue.mid"), (True, "disputed.mid")]:
        Path(__file__).with_name(name).write_bytes(build(conflict))
