"""Check the first/last tile per sheet against raw RGBA row slices from known source files."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("assets", type=Path, help="Plyr 100p VTT and the four matching JPEGs")
base = parser.parse_args().assets
cli = Path(__file__).resolve().parents[1] / "atlas_audit.py"
# The first and last cue of each sheet were read from Plyr's published VTT.
probes = [
    ("00:00.000", 1, 0, 0), ("00:48.999", 1, 1068, 600),
    ("00:49.000", 2, 0, 0), ("01:37.999", 2, 1068, 600),
    ("01:38.000", 3, 0, 0), ("02:26.999", 3, 1068, 600),
    ("02:27.000", 4, 0, 0), ("03:03.125", 4, 178, 500),
]
for when, sheet, x, y in probes:
    name = f"100p-{sheet:05}.jpg"
    with Image.open(base / name) as original:
        original.load()
        blob = original.convert("RGBA").tobytes()
        stride = original.width*4
    expected = b"".join(blob[row*stride+x*4:row*stride+(x+178)*4] for row in range(y,y+100))
    png = subprocess.check_output([sys.executable, cli, base/"100p.vtt", "--preview-at", when])
    with Image.open(BytesIO(png)) as tile:
        tile.load()
        assert tile.format == "PNG" and tile.size == (178,100) and tile.mode == "RGBA"
        assert expected == tile.tobytes(), (when, name)
    print(f"{when}  {name}  ({x},{y})  178x100  rgba_sha256={sha256(expected).hexdigest()}")
