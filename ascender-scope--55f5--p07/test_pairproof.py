import tempfile
import os
import shutil
import unittest
from pathlib import Path
from PIL import Image
from pairproof import raster_pair

FONT = Path(__file__).parent / "examples/adversary.ttf"

class PairProofTest(unittest.TestCase):
    def test_shift_preserves_vertical_overlap_but_changes_shared_pixels(self):
        with tempfile.TemporaryDirectory() as temp:
            png = Path(temp) / "two.png"
            aligned = raster_pair(FONT, "B", "D", "typo", 100, 0, png=png)
            shifted = raster_pair(FONT, "B", "D", "typo", 100, 70)
            with Image.open(png) as im:
                self.assertEqual(list(im.size), aligned["canvas_size"])
            self.assertGreater(aligned["shared_ink_pixels"], 0)
            self.assertEqual(shifted["raster_vertical_overlap_rows"], aligned["raster_vertical_overlap_rows"])
            self.assertEqual(shifted["shared_ink_pixels"], 0)

    def test_export_never_replaces_input_or_alias(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            src = root / "copy.ttf"
            shutil.copy2(FONT, src)
            alias = root / "alias.png"
            os.link(src, alias)
            sym = root / "symbol.png"
            sym.symlink_to(src)
            for target in (src, alias, sym):
                with self.assertRaises(FileExistsError):
                    raster_pair(src,"B","D","typo",50,0,png=target)
                self.assertEqual(src.read_bytes(), FONT.read_bytes())

    def test_missing_mapping_and_empty_ink(self):
        with self.assertRaisesRegex(ValueError, "mapping"):
            raster_pair(FONT,"Q","D","typo",50,0)
        self.assertEqual(raster_pair(FONT," ","D","typo",50,0)["shared_ink_pixels"],0)
