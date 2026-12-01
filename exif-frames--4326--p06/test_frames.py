import unittest
from itertools import product
from PIL import Image, ImageOps
from exif_frames import Frame


class RasterOracle(unittest.TestCase):
    def test_points_and_rectangles(self):
        for width, height in [(5, 3), (1, 5), (4, 1), (1, 1)]:
            for code in range(1, 9):
                with self.subTest(size=(width, height), code=code):
                    f = Frame(width, height, code)
                    raster = Image.new("L", (width, height))
                    raster.putdata(list(range(width * height)))
                    raster.getexif()[274] = code
                    view = ImageOps.exif_transpose(raster)
                    self.assertEqual(f.output_size, view.size)
                    for x, y in product(range(width), range(height)):
                        pt = f.point(x, y, pixel=True)
                        self.assertEqual(view.getpixel(pt), raster.getpixel((x, y)))
                        self.assertEqual(f.reverse().point(*pt, pixel=True), (x, y))
                    for x1, y1 in product(range(width), range(height)):
                        for x2, y2 in product(range(x1 + 1, width + 1), range(y1 + 1, height + 1)):
                            got = f.box([x1, y1, x2-x1, y2-y1])
                            u, v, w, h = got
                            source = raster.crop((x1, y1, x2, y2)).get_flattened_data()
                            mapped = view.crop((u, v, u+w, v+h)).get_flattened_data()
                            self.assertEqual(set(source), set(mapped))
                            self.assertEqual(f.reverse().box(got), [x1,y1,x2-x1,y2-y1])


class GeometryIdentity(unittest.TestCase):
    def test_view_refuses_changed_orientation_with_same_size(self):
        import copy
        import json
        from pathlib import Path
        from exif_frames import convert, read_manifest
        root = Path(__file__).parent / "examples"
        raw = json.loads((root / "raw.json").read_text())
        table = read_manifest(json.loads((root / "frames.json").read_text()))
        view = convert(copy.deepcopy(raw), table, "raw")
        changed = {**table, "card-6.jpg": Frame(32,20,8)}
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            convert(copy.deepcopy(view), changed, "display")
        reordered = {"unused": Frame(1,1,1), **dict(reversed(list(table.items())))}
        restored = convert(copy.deepcopy(view), reordered, "display")
        del restored["exif_frames"]
        self.assertEqual(restored, raw)
