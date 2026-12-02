"""Generate deterministic synthetic instrument revisions, independent of the codec."""
from pathlib import Path
import struct


def page(channel):
    return b"DV" + bytes([channel, 0]) + b"".join(
        struct.pack(">H", (position * 193 + channel * 41) % 65536)
        for position in range(126))


if __name__ == "__main__":
    dest = Path(__file__).resolve().parent
    pages = [page(i) for i in range(16)]
    (dest / "baseline.bin").write_bytes(b"".join(pages))
    note = b"\xff\0calibration-approved\n"
    (dest / "revision.bin").write_bytes(note + b"".join(pages[6:9] + pages[:6] + pages[10:]))
