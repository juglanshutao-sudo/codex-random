import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pymupdf as fitz
from PIL import ImageChops, ImageStat
from demo import specimen
from recall import freeze, load_run, pages_requested, plan, recall, select_sheets


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.source = self.base / "field.pdf"
        specimen(self.source)
        self.run = self.base / "run"
        self.out = self.base / "repair"

    def test_pair_order_and_duplex_extraction(self):
        freeze(self.source, self.run, 8)
        receipt = recall(self.run, "8,2,1-2,13", self.out, self.source)
        self.assertEqual([([8, 1], [2, 7]), ([None, 11], [12, 13])],
                         [(s["front"], s["back"]) for s in receipt["sheets"]])
        self.assertEqual([[1, 2], [3, 4]], [s["repair_faces"] for s in receipt["sheets"]])
        expected_faces = [0, 1, 6, 7]
        with fitz.open(self.run / "press.pdf") as press, fitz.open(self.out / "repair.pdf") as sub:
            self.assertEqual(4, len(sub))
            for i, face in enumerate(expected_faces):
                self.assertEqual(sub[i].rect, press[face].rect)
                self.assertEqual(sub[i].get_pixmap().digest, press[face].get_pixmap().digest)
            self.assertEqual(sub[0].rect, fitz.Rect(0, 0, 792, 612))
            # Independently compare each 396 x 612 tile with the source, including blank content.
            with fitz.open(self.source) as source:
                for face, pages in zip(sub, [[8, 1], [2, 7], [None, 11], [12, 13]]):
                    for side, p in enumerate(pages):
                        rect = fitz.Rect(side*396, 0, (side+1)*396, 612)
                        tile = face.get_pixmap(clip=rect)
                        if p:
                            difference = ImageChops.difference(tile.pil_image(), source[p-1].get_pixmap().pil_image())
                            self.assertLess(max(ImageStat.Stat(difference).mean), .02)
                        else:
                            self.assertEqual({255}, set(tile.samples))
        with fitz.open(self.out / "ticket.pdf") as ticket:
            self.assertEqual(1, len(ticket))
            self.assertIn("LAYER 2 OF 2", ticket[0].get_text())

    def test_all_448_positions_and_multi_signature_call(self):
        sheets = plan(448, 32, "compact")
        self.assertEqual((112, 14), (len(sheets), sheets[-1]["signature"]))
        cells = [p for s in sheets for p in s["front"] + s["back"]]
        self.assertEqual(list(range(1,449)), sorted(cells))
        cards = select_sheets(sheets, {1, 32, 33, 448})
        self.assertEqual([(1, 1), (2, 1), (14, 1)], [(s["signature"], s["depth"]) for s in cards])
        self.assertEqual([447, 418], cards[-1]["back"][::-1])

    def test_empty_streams_and_ending_policies(self):
        with fitz.open() as doc:
            doc.new_page(width=300, height=400)
            doc.save(self.base / "empty-page.pdf")
        for i, ending in enumerate(("full", "compact")):
            run = self.base / f"run-{i}"
            out = self.base / f"fix-{i}"
            frozen = freeze(self.base / "empty-page.pdf", run, 8, ending)
            self.assertEqual(2 if i == 0 else 1, len(frozen["sheets"]))
            job = recall(run, "1", out)
            self.assertEqual([None, 1], job["sheets"][0]["front"])
            with fitz.open(out / "repair.pdf") as doc:
                self.assertEqual(2, len(doc))
                self.assertTrue(all(set(p.get_pixmap().samples) == {255} for p in doc))

    def test_invalid_ranges_and_damaged_artifacts(self):
        for bad in ["", "1,", "1-0", "02-01", "14", "4--6", "xiv", "1-999999999999"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pages_requested(bad, 13)
        freeze(self.source, self.run, 8)
        with self.assertRaisesRegex(ValueError, "source PDF differs"):
            recall(self.run, "1", self.out, self.run / "press.pdf")
        self.assertFalse(self.out.exists())
        press = self.run / "press.pdf"
        raw = press.read_bytes()
        press.write_bytes(raw + b"\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            recall(self.run, "1", self.out)
        press.write_bytes(raw)
        recipe = self.run / "recipe.json"
        obj = json.loads(recipe.read_text())
        obj["recipe"]["signature_pages"] = 12
        recipe.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "checksum"):
            load_run(self.run)

    def test_file_errors_and_no_overwrite(self):
        freeze(self.source, self.run, 8)
        self.out.mkdir()
        (self.out / "preserve").write_text("saved")
        with self.assertRaisesRegex(ValueError, "already exists"):
            recall(self.run, "1", self.out)
        self.assertEqual("saved", (self.out / "preserve").read_text())
        result = subprocess.run([sys.executable, "recall.py", "recall", str(self.run), "--out",
                                 str(self.base/"bad"), "--pages", "0"], capture_output=True, text=True)
        self.assertEqual(2, result.returncode)
        self.assertIn("1..13", result.stderr)
        self.assertFalse((self.base/"bad").exists())

    def test_rotated_cropped_page(self):
        path = self.base / "rotated.pdf"
        with fitz.open() as doc:
            page = doc.new_page(width=380, height=300)
            page.insert_text((44, 42), "NORTH")
            page.draw_rect(fitz.Rect(240, 160, 290, 170), color=(1,0,0), fill=(1,0,0))
            page.set_cropbox(fitz.Rect(19, 10, 369, 290))
            page.set_rotation(90)
            doc.save(path)
        freeze(path, self.run, 4)
        with fitz.open(path) as source, fitz.open(self.run / "press.pdf") as press:
            tile = press[0].get_pixmap(clip=fitz.Rect(280, 0, 560, 350))
            self.assertEqual(tile.digest, source[0].get_pixmap().digest)

    def test_multi_page_ticket(self):
        freeze(self.source, self.run, 8)
        receipt = recall(self.run, "1-13", self.out)
        self.assertEqual(4, len(receipt["sheets"]))
        with fitz.open(self.out/"ticket.pdf") as doc:
            self.assertEqual(2, len(doc))
            self.assertIn("Ticket 2 of 2", doc[1].get_text())
            self.assertIn("7 / 8", doc[1].get_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
