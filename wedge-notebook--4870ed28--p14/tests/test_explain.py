import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SURFACE = ROOT / "examples/surface.json"


class ExplanationCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def cli(self, *args, status=0):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "run.py"), *map(str, args)],
            text=True, capture_output=True)
        self.assertEqual(proc.returncode, status, (proc.stdout, proc.stderr))
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout if status == 0 else proc.stderr

    def dump(self, name, obj):
        path = self.tmp / name
        path.write_text(json.dumps(obj), encoding="utf-8")
        return path

    def test_literal_types_and_trace(self):
        terms = [[2, ["x"]], [-3, ["x"]], [0, ["y"]], ["-3/5", ["y"]], ["+02/2", []]]
        book = self.dump("book.json", {"spaces":{"V":["x","y"]}, "cells":[
            {"id":"mixed","op":"form","space":"V","terms":terms}]})
        text = self.cli("run", book, "--trace", "mixed")
        self.assertEqual(text.count("term["), 5)
        for part in ["2 x", "−3 x", "0 y", "−3/5 y", "1 [0 + (1) = 1]"]:
            self.assertIn(part, text)
        full = json.loads(self.cli("run", book, "--json"))
        self.assertEqual([e["raw"] for e in full["cells"][0]["trace"]], terms)
        stored = self.dump("certificate.json", full)
        self.cli("verify", book, stored)
        full["cells"][0]["trace"][0]["raw"][0] = "2"
        self.cli("verify", book, self.dump("mutated.json", full), status=2)
        self.assertIn("term[1]", self.cli("run", SURFACE, "--trace", "alpha"))

    def explain(self, book, cell, *blade):
        return json.loads(self.cli("explain", book, cell, *blade, "--json"))

    def test_audit_positive_and_cancelled_coordinates(self):
        doc = self.explain(SURFACE, "on_sheet", "du", "dv")
        self.assertEqual(doc["coefficient"], "5/4")
        self.assertEqual([r["minor"] for r in doc["contributions"]], ["1/2","1"])
        self.assertEqual([r["delta"] for r in doc["contributions"]], ["1/4","1"])
        self.assertEqual([r["trace_delta"] for r in doc["contributions"]], ["1/4","1"])
        self.assertEqual(doc["contributions"][0]["matrix"], [["1","1"],["0","1/2"]])
        self.assertIn("5/4", self.cli("explain", SURFACE, "on_sheet", "du","dv"))
        doc = self.explain(SURFACE, "area", "dx","dy")
        self.assertEqual([r["delta"] for r in doc["contributions"]], ["1","-1"])
        self.assertEqual([r["swaps"] for r in doc["contributions"]], [0,1])
        self.assertEqual(doc["coefficient"], "0")

    def test_degenerate_and_empty_minors(self):
        book = json.loads(SURFACE.read_text())
        # Proportional rows cancel inside an individual source minor.
        book["maps"]["patch"]["matrix"] = [[1,2],[2,4],[3,6]]
        path = self.dump("degenerate.json", book)
        doc = self.explain(path, "on_sheet","du","dv")
        self.assertEqual([r["minor"] for r in doc["contributions"]], ["0","0"])
        self.assertTrue(all(r["delta"] == r["trace_delta"] == "0" for r in doc["contributions"]))
        self.assertEqual(doc["coefficient"], "0")
        self.assertEqual([e["delta"] for e in doc["contributions"][0]["products"]], ["3","-3"])
        doc = self.explain(path, "on_line")
        self.assertEqual(doc["contributions"][0]["matrix"], [])
        self.assertEqual(doc["contributions"][0]["minor"], "1")
        self.assertEqual(doc["coefficient"], "2/3")
        book["maps"]["patch"]["matrix"][2] = [0,0]
        doc = self.explain(self.dump("missing-row.json", book), "on_sheet","du","dv")
        self.assertTrue(all(r["products"] == [] and r["minor"] == "0" for r in doc["contributions"]))

    def test_fold_and_sparse_zero(self):
        book = ROOT / "examples/fold.json"
        doc = self.explain(book, "patch_reading","du","dv")
        self.assertEqual([row["minor"] for row in doc["contributions"]], ["0","1","2"])
        self.assertEqual([row["subtotal"] for row in doc["contributions"]], ["0","2","0"])
        self.assertEqual([row["delta"] for row in doc["contributions"][0]["products"]], ["4","-4"])
        self.cli("verify", book, ROOT/"evidence/fold-area.json")
        self.assertEqual(self.explain(book, "point_reading")["coefficient"], "3/7")
        absent = self.explain(SURFACE, "area","dx")
        self.assertEqual((absent["contributions"], absent["coefficient"]), ([], "0"))
        self.assertIn("没有可贡献", self.cli("explain", SURFACE, "area","dx"))

    def test_targeted_certificate_and_errors(self):
        doc = self.explain(SURFACE, "on_sheet","du","dv")
        self.cli("verify", SURFACE, self.dump("ok.json",doc))
        for field in ["matrix", "delta", "trace_delta", "products"]:
            with self.subTest(field=field):
                corrupted = copy.deepcopy(doc)
                corrupted["contributions"][0][field] = "999"
                self.cli("verify", SURFACE, self.dump("bad.json", corrupted), status=2)
        for cell, names in [("on_sheet",["dv","du"]),("on_sheet",["du","du"]),
                            ("on_sheet",["dx"]),("unknown",[]),("alpha",[])]:
            self.cli("explain", SURFACE, cell,*names,status=2)


if __name__ == "__main__":
    unittest.main()
