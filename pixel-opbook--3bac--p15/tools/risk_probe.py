"""External FFmpeg decodes a manually assembled QOI state-transition fixture."""
import hashlib
import struct
import subprocess

from pathlib import Path
from tempfile import TemporaryDirectory

# 62 initial opaque black pixels; literal red; cached black at slot 53;
# modular (-1,-2,+1); literal alpha change; same pixel for one more run.
payload = bytes.fromhex("fd fe e0 00 00 35 53 ff f0 00 01 00 c0")
stream = struct.pack(">4sIIBB", b"qoif", 67, 1, 4, 0) + payload + bytes(7) + b"\x01"
black = bytes((0, 0, 0, 255))
expected = black * 62 + bytes((224, 0, 0, 255)) + black + bytes((255, 254, 1, 255)) + bytes((240, 0, 1, 0)) * 2

if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        path = Path(temp, "probe.qoi")
        path.write_bytes(stream)
        decoded = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-threads", "1", "-"
        ])
    if decoded != expected:
        raise SystemExit("reference disagrees with the hand-worked raster")
    print(f"FFmpeg reconstructed {len(decoded)//4} pixels; RGBA SHA256 {hashlib.sha256(decoded).hexdigest()}")
