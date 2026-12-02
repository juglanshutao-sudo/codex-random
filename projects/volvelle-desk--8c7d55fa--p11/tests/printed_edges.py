"""Sample all four printed cutlines in the delivered A4 PDF with Poppler."""
import io
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from PIL import Image

folder = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "sample")
image = Image.open(io.BytesIO(subprocess.check_output([
    "pdftoppm", "-f", "1", "-l", "1", "-r", "254", "-singlefile", "-png", str(folder / "print.pdf")
]))).convert("RGB")
poly = ET.parse(folder / "face.svg").find(".//*[@id='aperture']")
vertices = [tuple(map(float, value.split(","))) for value in poly.get("points").split()]
if vertices[-1] == vertices[0]:
    vertices.pop()
assert len(vertices) == 4
for edge, (a, b) in enumerate(zip(vertices, vertices[1:] + vertices[:1]), 1):
    good = 0
    for t in (.15, .32, .5, .68, .85):
        x = round(10 * ((1-t) * a[0] + t * b[0]))
        y = round(10 * ((1-t) * a[1] + t * b[1]))
        patch = image.crop((x-2, y-2, x+3, y+3))
        good += any(r > 1.7*g and r < 210 and g < 120 for r,g,_ in (patch.getpixel((px, py)) for px in range(5) for py in range(5)))
    print(f"cut edge {edge}: {good}/5 printed samples")
    assert good == 5, f"missing cut guide on edge {edge}"
