"""Generate the original geometric cards and one-second test clip used in this example."""
import argparse
import struct
import subprocess
import zlib
from pathlib import Path


def draw_card(path, accent, reversed_stripe):
    width, height = 192, 108

    def chunk(label, payload):
        return struct.pack(">I", len(payload)) + label + payload + struct.pack(">I", zlib.crc32(label + payload))

    background = bytes((18, 26, 41))
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            stripe = (x - 9 * (y // 9)) % 38 < 8
            central = 35 < x < 156 and 30 < y < 77
            rows += accent if (central or (stripe != reversed_stripe and (x < 15 or x > 177))) else background
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(rows))) + chunk(b"IEND", b""))
    path.write_bytes(data)


def make_media(target):
    for folder in ("amber", "teal", "clips"):
        (target / folder).mkdir(parents=True, exist_ok=True)
    draw_card(target / "amber/title.png", bytes((239, 156, 53)), False)
    draw_card(target / "teal/title.png", bytes((49, 204, 181)), True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=s=192x108:r=15:d=1", "-c:v", "mpeg4", "-q:v", "4",
                    "-threads", "1", "-an", str(target / "clips/intro.mp4")], check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    make_media(p.parse_args().directory)
