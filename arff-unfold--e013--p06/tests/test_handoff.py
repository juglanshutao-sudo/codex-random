import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Handoff(unittest.TestCase):
    def setUp(self):
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        self.base = Path(state.name)
        self.source = ROOT / "examples/monitor.arff"
        self.bundle = self.base / "包"
        subprocess.run([sys.executable, "-B", str(ROOT/"unfold.py"), str(self.source),
                        str(self.bundle)], check=True, capture_output=True)

    def check(self):
        return subprocess.run([sys.executable, "-B", str(ROOT/"verify.py"), str(self.source),
                               str(self.bundle)], capture_output=True, text=True)

    def change(self, name, row, col, value):
        path = self.bundle / name
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))
        rows[row][col] = value
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows(rows)

    def assert_error(self, *fragments):
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stderr)

    def test_other_location_and_clean_bundle(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("20", result.stdout)

    def test_explicit_value_and_original_untouched(self):
        self.change("data.csv", 4, 2, "88")
        paths = [self.source, *self.bundle.iterdir()]
        before = [p.read_bytes() for p in paths]
        self.assert_error("data.csv", "行 4", "列 3", "visits", "'8'", "'88'", "行 11")
        self.assertEqual(before, [p.read_bytes() for p in paths])

    def test_origin_and_header(self):
        self.change("origins.csv", 2, 0, "explicit_zero")
        self.assert_error("origins.csv", "行 2", "列 1", "implicit_zero")
        self.change("origins.csv", 0, 0, "changed")
        self.assert_error("origins.csv", "表头", "changed")

    def test_dictionary_types_counts_levels(self):
        path = self.bundle / "dictionary.json"
        original = path.read_text(encoding="utf-8")
        for key, val in [("counts", None), ("levels", ["bad"]), ("index", False)]:
            doc = json.loads(original)
            if key == "counts":
                doc["attributes"][1]["counts"]["explicit_first"] = 7
            else:
                doc["attributes"][1][key] = val
            path.write_text(json.dumps(doc), encoding="utf-8")
            self.assert_error("dictionary.json", "attributes[1]", key)

    def test_extra_truncated_and_missing(self):
        path = self.bundle / "data.csv"
        original = path.read_bytes()
        with path.open("ab") as f:
            f.write(b"surplus\r\n")
        self.assert_error("data.csv", "多余", "行 6")
        path.write_bytes(original.splitlines(keepends=True)[0])
        self.assert_error("data.csv", "提前结束", "行 1")
        path.unlink()
        self.assert_error("data.csv")

    def test_malformed_package(self):
        path = self.bundle / "dictionary.json"
        path.write_text("{bad", encoding="utf-8")
        self.assert_error("dictionary.json")
        path = self.bundle / "data.csv"
        path.write_text('"abc', encoding="utf-8")
        self.assert_error("data.csv")
