import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def cli(*args, csv_input=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "premise_vault.py"), *args],
                          input=csv_input, text=True, capture_output=True, cwd=ROOT)


class CliTest(unittest.TestCase):
    def test_saved_basis_and_real_trace(self):
        basis = json.loads(cli("basis", "examples/archive.csv").stdout)
        report = json.loads(cli("check", "examples/archive.csv", "--given", "scan",
                                "--given", "public", "--want", "search").stdout)
        self.assertTrue(report["holds"])
        self.assertEqual(report["matching_objects"], ["A-01"])
        current = set(report["given"])
        for step in report["chain"]:
            rule = next(r for r in basis["rules"] if r["id"] == step["id"])
            self.assertEqual(set(step["before"]), current)
            self.assertLessEqual(set(rule["if"]), current)
            self.assertEqual(set(step["added"]), set(rule["then"]) - current)
            current.update(rule["then"])
            self.assertEqual(set(step["after"]), current)
        self.assertEqual(len(report["chain"]), 3)
        self.assertEqual(current, set(report["closure"]))
        self.assertLessEqual(set(report["want"]), current)

    def test_counterexample(self):
        report = json.loads(cli("check", "examples/archive.csv", "--given", "scan",
                                "--want", "public").stdout)
        self.assertFalse(report["holds"])
        self.assertEqual(report["counterexample"], {
            "object": "A-02", "csv_record": 3, "present": ["catalogued", "scan", "text"],
            "missing_from_target": ["public"]})

    def test_empty_extent_distinguishable_from_observed_truth(self):
        report = json.loads(cli("check", "-", "--given", "x", "--want", "y",
                                csv_input="object,x,y\nonly,0,0\n").stdout)
        self.assertTrue(report["holds"])
        self.assertTrue(report["vacuous"])
        self.assertEqual(report["matching_objects"], [])
        self.assertIsNone(report["counterexample"])
        report = json.loads(cli("check", "-", csv_input="object\nsolo\n").stdout)
        self.assertTrue(report["holds"])
        self.assertFalse(report["vacuous"])
        self.assertEqual(report["support"], 1)

    def test_quoted_unicode_and_hyphen(self):
        result = cli("close", "-", "--given=-x",
                     csv_input='\ufeffobject,-x,"采,集"\r\n"一,二",1,1\r\n')
        self.assertEqual(json.loads(result.stdout)["closure"], ["-x", "采,集"])

    def test_invalid_data_and_queries(self):
        for csv_input in ["", "id,x\nz,1\n", "object,x,x\n", "object,x,\n",
                          "object,x\nz,2\n", "object,x\n,1\n", "object,x\nz,1\nz,0\n",
                          "object,x\nz\n", 'object,x\n"z,1\n',
                          "object," + ",".join(f"x{i}" for i in range(17))]:
            result = cli("basis", "-", csv_input=csv_input)
            self.assertEqual(result.returncode, 2)
            self.assertTrue(result.stderr)
            self.assertEqual(result.stdout, "")
        self.assertEqual(cli("close", "-", "--given", "absent",
                             csv_input="object,x\nx,0\n").returncode, 2)


if __name__ == "__main__":
    unittest.main()
