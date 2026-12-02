"""Optional independent vector geometry check. pip install pymupdf"""
from pathlib import Path
import pymupdf

card = pymupdf.open(Path(__file__).with_name("valley.pdf"))
assert len(card) == 1
page = card[0]
mm = 72/25.4
size = [v/mm for v in (page.rect.width, page.rect.height)]
assert max(abs(v-t) for v,t in zip(size, (210,148))) < .001
ruler = []
for path in page.get_drawings():
    for step in path["items"]:
        if step[0] == "l":
            _, a, b = step
            if abs(a.y/mm-128) < .001 and abs(b.y/mm-128) < .001:
                ruler.append((b.x-a.x)/mm)
assert len(ruler) == 1 and abs(ruler[0]-50) < .001, ruler
blocks = page.get_text("blocks")
for box in blocks:
    assert page.rect.contains(pymupdf.Rect(*box[:4])), box
print(f"One PDF page {size[0]:.4f} x {size[1]:.4f} mm")
print(f"Vector ruler between the two endpoint centerlines: {ruler[0]:.5f} mm")
print(f"All {len(blocks)} extracted text blocks are inside the page.")
