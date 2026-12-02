import csv
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit import audit, measure


def run_cli(doc, masks, *flags):
    result = subprocess.run([sys.executable, str(ROOT / "audit.py"), str(doc), str(masks), *flags],
                            capture_output=True, text=True)
    return result.returncode, list(csv.DictReader(io.StringIO(result.stdout))), result.stderr


class DeliveryTests(unittest.TestCase):
    def test_official(self):
        sample = ROOT / "examples/official"
        code, rows, err = run_cli(sample / "annotations.json", sample / "masks", "--inventory")
        self.assertEqual((code, len(rows)), (0, 52), err)
        self.assertEqual(sum(r["kind"] == "segment" for r in rows), 50)
        for iid, w, h, void in [(142238, 640, 427, 2712), (439180, 640, 360, 7189)]:
            group = [r for r in rows if int(r["image_id"]) == iid]
            self.assertEqual(sum(int(r["pixel_area"]) for r in group), w * h)
            self.assertEqual(next(r["pixel_area"] for r in group if r["kind"] == "void"), str(void))

    def test_hand(self):
        sample = ROOT / "examples/hand"
        code, rows, _ = run_cli(sample / "clean.json", sample / "masks")
        self.assertEqual(code, 0)
        same_id = [r for r in rows if r["segment_id"] == "65537"]
        self.assertEqual([r["pixel_bbox"] for r in same_id], ["[3,2,1,1]", "[0,0,1,1]"])
        code, rows, _ = run_cli(sample / "broken.json", sample / "masks")
        self.assertEqual(code, 1)
        bad = {r["segment_id"]: r["issues"].split("|") for r in rows if r["issues"]}
        self.assertEqual(bad, {"0": ["declared_void"], "222": ["json_only"],
                              "257": ["unknown_category", "area_mismatch", "bbox_mismatch"],
                              "65537": ["png_only"]})

    def test_random_pixel_oracle(self):
        rng = random.Random(142238)
        for _ in range(35):
            width, height = rng.randint(1, 33), rng.randint(1, 16)
            coords = {}
            colors = []
            palette = [0, 255, 256, 257, 65537, 2**24 - 1, rng.randrange(2**24)]
            for y in range(height):
                for x in range(width):
                    sid = rng.choice(palette)
                    coords.setdefault(sid, []).append((x, y))
                    colors.append(tuple(sid.to_bytes(3, "little")))
            image = Image.new("RGB", (width, height))
            image.putdata(colors)
            measured = measure(image)
            self.assertEqual(measured.keys(), coords.keys())
            for sid, points in coords.items():
                xs, ys = zip(*points)
                expected = [min(xs), min(ys), max(xs)-min(xs)+1, max(ys)-min(ys)+1]
                region = measured[sid]
                self.assertEqual((region.area, region.bbox()), (len(points), expected))
                self.assertEqual((region.first_x, region.top), points[0])

    def test_files_and_manifest(self):
        source = ROOT / "examples/hand"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = json.loads((source / "clean.json").read_text())
            Image.new("P", (4, 3)).save(root / "10.png")
            Image.new("RGB", (1, 1)).save(root / "extra.png")
            doc["annotations"][1]["file_name"] = "../outside.png"
            doc["images"].append(dict(id=12, width=5, height=1))
            doc["annotations"].append(dict(image_id=20, file_name="missing.png", segments_info=[]))
            issues = {r["issues"] for r in audit(doc, root, True) if r["issues"]}
            self.assertEqual(issues, {"unknown_image", "invalid_mask_path", "unreadable_mask",
                                      "unreferenced_png", "missing_annotation"})

    def test_invalid_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "bad.json"
            doc.write_text("[]")
            code, _, err = run_cli(doc, tmp)
            self.assertEqual(code, 2)
            self.assertIn("expected a JSON object", err)


if __name__ == "__main__":
    unittest.main()
