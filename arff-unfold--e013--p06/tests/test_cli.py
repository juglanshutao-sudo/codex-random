import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Conversion(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.dest = self.base / "result"

    def run_file(self, path):
        return subprocess.run([sys.executable, "-B", str(ROOT / "unfold.py"), str(path),
                               str(self.dest)], text=True, capture_output=True)

    def csv(self, name):
        with (self.dest / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.reader(stream))

    def convert(self, path):
        result = self.run_file(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((self.dest / "dictionary.json").read_text(encoding="utf-8"))

    def sample(self, text):
        path = self.base / "input.arff"
        path.write_text(text, encoding="utf-8")
        return path

    def test_reference(self):
        meta = self.convert(ROOT / "evidence/probe.arff")
        self.assertEqual(self.csv("data.csv"), [["amount","station","count"],
            ["0","west","0"], ["?","east","3"], ["0","west","0"]])
        self.assertEqual(self.csv("origins.csv")[1:], [
            ["explicit_zero","explicit_first","implicit_zero"],
            ["explicit_missing","explicit_other","explicit_other"],
            ["implicit_zero","implicit_first","implicit_zero"]])
        self.assertEqual(meta["rows"], {"total":3,"dense":0,"sparse":3})
        self.assertEqual(meta["attributes"][2]["counts"]["implicit_zero"], 2)

    def test_full_quotes_and_null(self):
        meta = self.convert(ROOT / "examples/monitor.arff")
        data = self.csv("data.csv")
        missing = meta["missing_csv"]
        self.assertNotEqual(missing, "?")
        self.assertEqual(data[0], ["积水, cm", "station", "visits", "ratio"])
        self.assertEqual(data[1:], [["0","西区",missing,"1.250"],["0","西区","0","0"],
            [missing,"东区, 下游","0","0"],["0","?","8","-2e-3"],["0","50%","0","-0"]])
        self.assertEqual(meta["attributes"][1]["levels"], ["西区","东区, 下游","?","50%"])
        for attr in meta["attributes"]:
            self.assertEqual(sum(attr["counts"].values()), 5)

    def test_real_lenses_against_original_codes(self):
        self.convert(ROOT / "examples/lenses.arff")
        codes = [{"young":1},{"myope":1,"hypermetrope":2},{"no":1,"yes":2},
                 {"reduced":1,"normal":2},{"hard":1,"soft":2,"none":3}]
        decoded = [[int(row[0]), *[lookup[val] for lookup,val in zip(codes, row[1:])]]
                   for row in self.csv("data.csv")[1:]]
        self.assertEqual(decoded, [
            [1,1,1,1,1,3], [2,1,1,1,2,2], [3,1,1,2,1,3], [4,1,1,2,2,1],
            [5,1,2,1,1,3], [6,1,2,1,2,2], [7,1,2,2,1,3], [8,1,2,2,2,1],
        ])

    def test_empty_data_and_escapes(self):
        path = self.sample("""@relation sample
@attribute label {"O\\'Brien","", '?','?~1'}
@attribute v integer
@data
""")
        meta = self.convert(path)
        self.assertEqual(meta["rows"]["total"], 0)
        self.assertEqual(meta["attributes"][0]["levels"], ["O'Brien", "", "?", "?~1"])
        self.assertEqual(meta["missing_csv"], "?~2")

    def test_tabs_alias_and_verbatim_numbers(self):
        path = self.sample("@relation r\n@attribute a integer\n@attribute b real\n@data\n1.5\t-0.00e2\n")
        self.convert(path)
        self.assertEqual(self.csv("data.csv")[1], ["1.5", "-0.00e2"])
        self.assertEqual(self.csv("origins.csv")[1], ["explicit_other","explicit_zero"])

    def test_error_preserves_output(self):
        header = "@relation r\n@attribute a real\n@attribute b {yes,no}\n@data\n"
        for row in ("{1 no,0 1}","{0 1,0 2}","{2 1}","{0 }","{0 inf}", "1,no,no",
                    "1,other","1,","{1 'yes}", "{1 no}, {2}", "{1no}", "{0 1,}"):
            with self.subTest(row=row):
                result = self.run_file(self.sample(header+"0,yes\n"+row+"\n"))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("行 6", result.stderr)
                self.assertFalse(self.dest.exists())
                self.assertFalse(any(self.base.glob(".unfold-*")))

    def test_rejects_bad_headers(self):
        for body in ("@attribute s date", "@attribute a {x,x}", "@attribute x {}",
                     "@attribute x numeric\n@attribute x real", "@attribute s STRING",
                     "@attribute s RELATIONAL"):
            with self.subTest(body=body):
                result = self.run_file(self.sample("@relation r\n"+body+"\n@data\n"))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("行 ", result.stderr)
                self.assertFalse(self.dest.exists())

    def test_existing_directory_is_untouched(self):
        self.dest.mkdir()
        (self.dest/"keep").write_text("版 1")
        result = self.run_file(ROOT/"examples/monitor.arff")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(p.name for p in self.dest.iterdir()), ["keep"])
