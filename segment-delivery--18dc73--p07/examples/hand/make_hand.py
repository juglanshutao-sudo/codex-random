"""Build two hand-drawn masks and a deliberately inconsistent delivery."""
import json
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
maps = {
    10: [[0, 257, 257, 0], [0, 257, 0, 0], [0, 0, 0, 65537]],
    11: [[65537, 0]],
}
for iid, matrix in maps.items():
    png = Image.new("RGB", (len(matrix[0]), len(matrix)))
    png.putdata([tuple(s.to_bytes(3, "little")) for row in matrix for s in row])
    png.save(here / "masks" / f"{iid}.png")

def seg(sid, area, box, category=1):
    return dict(id=sid, area=area, bbox=box, category_id=category, iscrowd=0)

doc = {
    "images": [dict(id=iid, width=len(matrix[0]), height=len(matrix), file_name=f"{iid}.jpg")
               for iid, matrix in maps.items()],
    "categories": [dict(id=1, name="marker", isthing=1, color=[0, 127, 255], supercategory="hand")],
    "annotations": [
        dict(image_id=10, file_name="10.png", segments_info=[
            seg(257, 3, [1, 0, 2, 2]), seg(65537, 1, [3, 2, 1, 1])]),
        dict(image_id=11, file_name="11.png", segments_info=[seg(65537, 1, [0, 0, 1, 1])]),
    ],
}
def save(name):
    (here / name).write_text(json.dumps(doc, indent=2) + "\n")

save("clean.json")
doc["annotations"][0]["segments_info"] = [
    seg(257, 2, [1, 0, 1, 2], 99), seg(222, 1, [3, 2, 1, 1]), seg(0, 8, [0, 0, 4, 3])]
save("broken.json")
