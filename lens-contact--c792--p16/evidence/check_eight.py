"""Render the maximum rows and measure space from the legend to the divider."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import pymupdf

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    data = json.loads((root/"examples/valley.json").read_text())
    data["stops"] = [4,5.6,8,11,16,22,32,45]
    source, output = (Path(tmp)/s for s in ["case.json", "chart.pdf"])
    source.write_text(json.dumps(data))
    subprocess.run([sys.executable,"-B",str(root/"focus.py"),str(source),"--pdf",str(output)],
                   stdout=subprocess.DEVNULL, check=True)
    page = pymupdf.open(output)[0]
    mm = 72/25.4
    key, = page.search_for("Bars show focus limits.")
    lines = [s for path in page.get_drawings() for s in path["items"]
             if s[0]=="l" and abs(s[1].y - s[2].y) < .001 and (s[2].x - s[1].x)/mm > 180]
    next_rule = min(s[1].y for s in lines if s[1].y>key.y0)
    clearance = (next_rule - key.y1) / mm
    assert clearance >= 2, clearance
    page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(root/"evidence/eight-stops.png")
    print(f"8-row legend clears the divider by {clearance:.3f} mm, minimum 2 mm.")
