import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from plot import export
from readback import check, NS

BASE = Path(__file__).resolve().parent


class PlotTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def render(self, text):
        recipe = self.root / "sample.plot"
        recipe.write_text(text, encoding="utf-8")
        out = self.root / "out"
        export(recipe, out)
        return check(out / "sheets.pef", out / "proof.txt")

    def test_unicode_orientations_with_singletons(self):
        p = ["title Six needles", "canvas 12 3", "sheet 2 1"]
        want = {(0,0), (2,1), (4,2), (7,0), (9,1), (11,2)}
        p += [f"point {x} {y}" for x, y in sorted(want)]
        pages, dots = self.render("\n".join(p))
        self.assertEqual((pages, dots), (3, want))
        self.assertEqual((self.root / "out/proof.txt").read_text().strip(), "⠁⠂⠄⠈⠐⠠")

    def test_edge_partial_and_blank_tiles(self):
        source = BASE / "examples/seam.plot"
        pages, dots = self.render(source.read_text())
        want = {(0,0), (1,2), (4,6), (8,6)}
        want.update((3,y) for y in range(7))
        want.update((x,5) for x in range(4,9))
        self.assertEqual((pages, dots), (6, want))

    def test_ring_and_paths(self):
        _, dots = self.render("title Cross\ncanvas 7 7\nsheet 4 3\nring 3 3 1\npath 0 0 2 0 2 2\nbox 5 5 6 6")
        self.assertEqual(dots, {(3,2),(2,3),(4,3),(3,4),(0,0),(1,0),(2,0),(2,1),(2,2),
                                (5,5),(6,5),(5,6),(6,6)})

    def test_reversed_line(self):
        from plot import line
        for x in range(5):
            for y in range(5):
                self.assertEqual(set(line((2,2),(x,y))), set(line((x,y),(2,2))))

    def test_missing_or_invalid_input(self):
        p = self.root / "bad"
        out = self.root / "out"
        for cmd in ["point 4 1", "ring 0 0 2", "path 1 2 3", "arc 1 2", "canvas 2 2"]:
            p.write_text("title Bad\ncanvas 4 4\nsheet 1 1\n" + cmd)
            run = subprocess.run([sys.executable, BASE/"plot.py", p, out], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn(b"line 4", run.stderr)
            self.assertFalse(out.exists())

    def test_imported_proof_mismatch_and_page_overflow(self):
        self.render("title Edge\ncanvas 3 4\nsheet 1 1\npoint 2 3")
        pef = self.root / "out/sheets.pef"
        proof = self.root / "out/proof.txt"
        root = ET.parse(pef)
        cell = root.findall(".//p:row", NS)[-1]
        cell.text = "⠉"
        root.write(pef, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            check(pef, proof)
        proof.write_text(proof.read_text().replace("⠁","⠉"))
        with self.assertRaisesRegex(ValueError, "partial-cell"):
            check(pef, proof, (3,4))

    def test_unexpected_sheet_children_are_not_skipped(self):
        self.render("title Edge\ncanvas 2 3\nsheet 1 1\npoint 0 0")
        pef = self.root / "out/sheets.pef"
        proof = self.root / "out/proof.txt"
        for parent in ("body", "volume", "section", "page"):
            tree = ET.parse(pef)
            node = tree.find(".//p:" + parent, NS)
            ET.SubElement(node, "{" + NS["p"] + "}graphic")
            changed = self.root / (parent + ".pef")
            tree.write(changed)
            with self.assertRaisesRegex(ValueError, "unexpected"):
                check(changed, proof)

    def test_existing_export_preserved(self):
        recipe = BASE / "examples/confluence.plot"
        out = self.root / "out"
        export(recipe, out)
        first = (out/"sheets.pef").read_bytes()
        with self.assertRaisesRegex(ValueError, "exists"):
            export(BASE / "examples/seam.plot", out)
        self.assertEqual((out/"sheets.pef").read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
