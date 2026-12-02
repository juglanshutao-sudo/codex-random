"""Rebuild the six-page OCR-D sample from an immutable source revision."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parent
REVISION = "379f597a8dada882e6c2e4f509dbf9fdf2ebffa1"
SOURCE = f"https://raw.githubusercontent.com/OCR-D/gt_structure_text/{REVISION}/data"
PAGES = {
    "alberti_pictura_1540": ("train", ["0008", "0009"]),
    "arnold_ketzerhistorie01_1699": ("train", ["0114", "0115"]),
    "estor_rechtsgelehrsamkeit02_1758": ("holdout", ["0117", "0819"]),
}


def fetch(url):
    with urllib.request.urlopen(url, timeout=40) as response:
        return response.read()


def export():
    (ROOT / "pages").mkdir(exist_ok=True)
    manifest, rows, sources = [], [], []
    for volume, (split, scans) in PAGES.items():
        for scan in scans:
            page = f"{volume}_{scan}"
            url = f"{SOURCE}/{volume}/GT-PAGE/{page}"
            raw = fetch(url + ".tif")
            xml = fetch(url + ".xml")
            tree = ET.fromstring(xml).find("{*}Page")
            with Image.open(io.BytesIO(raw)) as source:
                assert source.size == (int(tree.get("imageWidth")), int(tree.get("imageHeight")))
                width, height = source.size
                size = (800, round(800 * height / width))
                image_file = "pages/" + page + ".jpg"
                source.convert("L").resize(size, Image.Resampling.LANCZOS).save(ROOT / image_file, quality=88)
            manifest.append([page, split, image_file])
            for region in tree.findall("{*}TextRegion"):
                label = {"paragraph": "body", "marginalia": "margin"}.get(region.get("type"))
                if label is None:
                    continue
                for line in region.findall("{*}TextLine"):
                    points = line.find("{*}Coords").get("points")
                    xs, ys = zip(*(map(int, p.split(",")) for p in points.split()))
                    box = (math.floor(min(xs) * size[0] / width), math.floor(min(ys) * size[1] / height),
                           math.ceil((max(xs) + 1) * size[0] / width), math.ceil((max(ys) + 1) * size[1] / height))
                    rows.append([page, line.get("id"), *box, label])
            sources.append(dict(page=page, volume=volume, tiff=url + ".tif", page_xml=url + ".xml",
                                tiff_sha256=hashlib.sha256(raw).hexdigest(), xml_sha256=hashlib.sha256(xml).hexdigest(),
                                original_size=[width, height], local_size=size))
    for filename, header, data in [
        ("pages.csv", "page,split,image", manifest),
        ("regions.csv", "page,id,x0,y0,x1,y1,label", rows)
    ]:
        with (ROOT / filename).open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header.split(","))
            writer.writerows(data)
    (ROOT / "sources.json").write_text(json.dumps(sources, indent=2) + "\n")
    print(f"{len(manifest)} pages, {len(rows)} line boxes")


if __name__ == "__main__":
    export()
