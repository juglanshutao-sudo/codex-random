"""Inspect the actual page vectors emitted by Chromium, with PyMuPDF."""
import json
import math
import sys
import pymupdf

doc = pymupdf.open(sys.argv[1])
rows = []
for page in doc:
    bars = []
    for drawing in page.get_drawings():
        for item in drawing["items"]:
            if item[0] != "l":
                continue
            p, q = item[1:3]
            length = math.hypot(q.x - p.x, q.y - p.y) * 25.4 / 72
            if abs(length-50) < .05 and p.y > 775 and abs(q.y-p.y) < .01:
                bars.append(round(length, 5))
    assert len(bars) == 1, (page.number, bars)
    size = [round(v * 25.4 / 72, 3) for v in (page.rect.width, page.rect.height)]
    assert abs(size[0]-210) < .15 and abs(size[1]-297) < .15, size
    rows.append(dict(page=page.number+1, page_mm=size, calibration_mm=bars[0]))
print(json.dumps(rows, indent=2))
