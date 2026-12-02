"""Check one premise against the two original COCO masks using Pillow's color histogram."""
from pathlib import Path
import json
from PIL import Image

source = Path(__file__).resolve().parents[1] / "examples" / "official"
dataset = json.loads((source / "annotations.json").read_text())
for annotation in dataset["annotations"]:
    with Image.open(source / "masks" / annotation["file_name"]) as png:
        histogram = png.getcolors(png.width * png.height)
        area = {int.from_bytes(bytes(rgb), "little"): n for n, rgb in histogram}
    expected = {s["id"]: s["area"] for s in annotation["segments_info"]}
    void_area = area.pop(0, 0)
    print(f"image={annotation['image_id']} segments={len(area)} void_pixels={void_area} "
          f"id_set_matches={expected.keys() == area.keys()} "
          f"declared_area_mismatches={sum(area.get(i) != a for i, a in expected.items())}")
    assert expected == area
