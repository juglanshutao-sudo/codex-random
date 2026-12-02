"""Measure heading extents with Inkscape 1.4 independently of the layout code."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
cases = ["winter-willow-with-long-windblown-branches", "W"*90, "夏日林间的树影"*8, "Fen-Plume"]
measurements = []
with tempfile.TemporaryDirectory() as directory:
    for title in cases:
        src = Path(directory) / (title+".sprig")
        svg = src.with_suffix(".svg")
        src.write_text("axiom F")
        subprocess.run([sys.executable, str(ROOT/"sprigtrace.py"), str(src), "-d", "0", "-o", str(svg)], check=True, stdout=subprocess.DEVNULL)
        xml = ET.parse(svg)
        heading = next(node for node in xml.iter() if node.tag.endswith("text") and node.get("y") == "98")
        heading.set("id", "measure")
        xml.write(svg, encoding="utf-8")
        output = subprocess.check_output(["inkscape", str(svg), "--query-id=measure", "--query-x", "--query-width"], stderr=subprocess.DEVNULL)
        x, width = map(float,output.split())
        assert 32 <= x and x+width <= 768, (title, x, width)
        measurements.append(dict(title=title, x=x, width=width, right=x+width))
print(json.dumps(measurements, indent=2, ensure_ascii=False))
