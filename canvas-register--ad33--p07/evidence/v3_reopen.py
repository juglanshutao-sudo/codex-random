"""Reopen a two-Canvas static publication by identifier and inspect each line independently."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "evidence/v3-demo/manifest.json"


def as_file(identifier):
    uri = urlsplit(identifier)
    assert uri.scheme == "http" and uri.netloc == "127.0.0.1:8765"
    path = (ROOT / uri.path.lstrip("/")).resolve()
    assert path.is_relative_to(ROOT) and path.is_file(), identifier
    return path


def main():
    manifest = json.loads(MANIFEST.read_text())
    assert as_file(manifest["id"]) == MANIFEST
    raw = []
    known_ids = set()
    expected_lines = {
        "The ferry dock opened at dawn.": (1161, (83, 80, 21, 330)),
        "Lanterns shine across the quay.": (1149, (33, 82, 21, 328)),
    }
    for canvas in manifest["items"]:
        cid = canvas["id"]
        paint = canvas["items"][0]["items"][0]
        region = paint["target"]
        source = region["source"]
        assert (source["id"] if isinstance(source, dict) else source) == cid
        x, y, w, h = map(int, region["selector"]["value"].split("pixel:")[1].split(","))
        image_path = as_file(paint["body"]["id"])
        image = Image.open(image_path).convert("L")
        assert (w, h) == image.size
        dark = {(cx + x, cy + y) for cx in range(w) for cy in range(h) if image.getpixel((cx, cy)) < 120}
        ref = canvas["annotations"][0]["id"]
        page = json.loads(as_file(ref).read_text())
        assert page["id"] == ref and len(page["items"]) == 2
        checked = []
        covered = set()
        for line in page["items"]:
            assert line["id"] not in known_ids
            known_ids.add(line["id"])
            assert line["motivation"] == "supplementing" and line["textGranularity"] == "line"
            target, rect = line["target"].split("#xywh=")
            assert target == cid
            left, top, width, height = map(int, rect.split(","))
            hits = {(u, v) for u, v in dark if left <= u < left + width and top <= v < top + height}
            assert not hits & covered
            covered.update(hits)
            text = line["body"]["value"]
            count, box = expected_lines[text]
            assert len(hits) == count
            assert (left-x, top-y, width, height) == box
            xs, ys = zip(*hits)
            assert (min(xs), min(ys), max(xs) + 1, max(ys) + 1) == (left, top, left+width, top+height)
            checked.append({"text": text, "xywh": rect, "dark_pixels": len(hits)})
        assert covered == dark
        raw.append({"canvas": cid, "painting_offset": [x, y],
                    "image_file": image_path.relative_to(ROOT).as_posix(),
                    "annotation_file": as_file(ref).relative_to(ROOT).as_posix(),
                    "lines": checked, "missed_pixels": len(dark - covered)})
    assert len(raw) == 2 and len(known_ids) == 4
    print(json.dumps(raw, indent=2))


if __name__ == "__main__":
    main()
