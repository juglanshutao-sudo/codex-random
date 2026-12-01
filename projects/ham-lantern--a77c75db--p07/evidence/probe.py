"""Construct two independent small fixtures, compare hand-computed colors to FFmpeg."""
from pathlib import Path
import struct
import subprocess

root = Path(__file__).resolve().parent
codes = [[1, 0x1A, 0x2B, 0x3C], [0x1F, 0x3E, 0x2D, 0]]
expected = bytes.fromhex("445566 4455aa bb55aa bbccaa 1122ff 11eeff ddeeff 112233")
cmap = bytes.fromhex("112233 445566") + bytes(14 * 3)

def chunk(tag, data):
    return tag + struct.pack(">I", len(data)) + data + bytes(len(data) % 2)

for compressed in (0, 1):
    body = b""
    for row in codes:
        for plane in range(6):
            head = sum(((value >> plane) & 1) << (7 - x) for x, value in enumerate(row))
            plane_row = bytes([head, head if plane % 2 else 0])
            if compressed:
                # Independent plane row, including -128 (no-op), literal and repeat commands.
                plane_row = b"\x80" + (b"\xff" + bytes([head]) if plane % 2 else b"\x01" + plane_row)
            body += plane_row
    bmhd = struct.pack(">HHhhBBBBHBBhh", 4, 2, 0, 0, 6, 0, compressed, 0, 0, 1, 1, 4, 2)
    data = b"ILBM" + chunk(b"BMHD", bmhd) + chunk(b"CMAP", cmap) + chunk(b"CAMG", struct.pack(">I", 0x800)) + chunk(b"BODY", body)
    target = root / ("byterun.iff" if compressed else "raw.iff")
    target.write_bytes(chunk(b"FORM", data))
    rgb = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(target), "-frames:v", "1",
                                   "-threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    print(target.name, len(rgb), " ".join(rgb[i:i+3].hex() for i in range(0, len(rgb), 3)))
    assert rgb == expected
