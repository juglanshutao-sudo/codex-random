"""Rebuild our original 12 × 7 RGBA teaching raster and its encoded example."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from opbook import make_pam
from qoi_codec import Header, encode

# Two distinct colors with the same hash because their red values differ by 64.
a = (23, 63, 97, 255)
b = (87, 63, 97, 255)
c = (23, 63, 98, 255)
pixels = [(0, 0, 0, 255)] * 63 + [
    (255, 254, 1, 255), (10, 7, 7, 255), a, c, a, b, c, a,
    (23, 63, 97, 7), (23, 63, 97, 7), (200, 20, 10, 7), (0, 0, 0, 0),
    (0, 0, 0, 0), (1, 1, 1, 0), (0, 0, 0, 0), a, b, a, c, b, c,
]
if __name__ == "__main__":
    header = Header(12, 7, 4, 0)
    raw = b"".join(map(bytes, pixels))
    dest = ROOT / "examples"
    (dest / "workshop.pam").write_bytes(make_pam(12, 7, 4, raw))
    (dest / "workshop.qoi").write_bytes(encode(header, raw))
