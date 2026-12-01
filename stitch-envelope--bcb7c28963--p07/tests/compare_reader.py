"""Optional reference run. Install pyembroidery==1.5.1 in an isolated venv."""
import hashlib
import importlib.metadata
from pathlib import Path
import sys

from pyembroidery import DstReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dst_records import decode


class RawSink:
    """Receive pyembroidery decoder callbacks before trim interpolation."""
    def __init__(self):
        self.points = []
        self.x = self.y = 0

    def add(self, command, dx=0, dy=0):
        self.x += dx
        self.y += dy
        self.points.append((command, self.x, -self.y))

    def stitch(self, dx, dy): self.add("stitch", dx, dy)
    def move(self, dx, dy): self.add("jump", dx, dy)
    def sequin_mode(self, dx, dy): self.add("sequin_mode", dx, dy)
    def sequin_eject(self, dx, dy): self.add("sequin_eject", dx, dy)
    def color_change(self, dx, dy): self.add("color_change", dx, dy)
    def end(self): self.add("end")
    def interpolate_trims(self, *args): pass


def compare(path):
    data = path.read_bytes()
    _, records, _ = decode(data)
    sink = RawSink()
    with path.open("rb") as stream:
        stream.seek(512)
        DstReader.dst_read_stitches(stream, sink)
    observed = [(r.command, *r.end) for r in records]
    if observed != sink.points:
        raise ValueError(f"Mismatch: {path}")
    print(f"{path.name}  SHA256 {hashlib.sha256(data).hexdigest()}")
    print(f"pyembroidery {importlib.metadata.version('pyembroidery')} | {len(records)} raw records match | "
          f"last XY {records[-1].end} (0.1 mm, Y up)")


if __name__ == "__main__":
    for arg in sys.argv[1:] or [ROOT / "examples" / "Star.DST"]:
        compare(Path(arg))
