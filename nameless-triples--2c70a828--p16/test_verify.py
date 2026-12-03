import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from verify import InvalidCertificate, read_graph, verify

ROOT = Path(__file__).resolve().parent


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT/"evidence/v2/w3c-comparison.json").read_text())
        self.left = read_graph(ROOT/"examples/w3c-diamond.nt")
        self.right = read_graph(ROOT/"examples/w3c-diamond-relabeled.nt")

    def test_witness_needs_no_search(self):
        result = verify(self.report, self.left, self.right, 0)
        self.assertEqual((result["status"], result["matched_triples"]), ("verified", 4))

    def test_wrong_bijection_displays_edge_and_line(self):
        m = self.report["left_to_right"]
        m["_:e0"], m["_:e1"] = m["_:e1"], m["_:e0"]
        r = verify(self.report, self.left, self.right, 0)
        self.assertEqual((r["status"], r["source_lines"]), ("invalid", [1]))
        self.assertIn("_:c14n0", r["mapped_but_absent"])

    def test_nonbijection_and_provenance_change(self):
        cases = [("source_lines", [[True], [2], [3], [4]]), ("source_lines", [[2],[1],[3],[4]]),
                 ("sha256", "fake"), ("mapping", {}), ("canonical", "")]
        for field, value in cases:
            with self.subTest(field=field):
                report = copy.deepcopy(self.report)
                report["left"][field] = value
                with self.assertRaises(InvalidCertificate):
                    verify(report, self.left, self.right, 100)

    def test_false_inequality_yields_counterexample(self):
        self.report["status"] = "different"
        del self.report["left_to_right"]
        r = verify(self.report, self.left, self.right, 6)
        self.assertEqual(r["status"], "invalid")
        self.assertEqual(r["counterexample"]["_:e0"], "_:c14n2")

    def test_true_inequality_budget_boundary_public_cli(self):
        for budget, code, status in [(719,3,"undecided"), (720,0,"verified")]:
            r = subprocess.run([sys.executable,"-B",str(ROOT/"verify.py"),
                                str(ROOT/"evidence/v3/prism-k33.json"),
                                str(ROOT/"examples/prism.nt"),str(ROOT/"examples/k33.nt"),
                                "--budget",str(budget)],capture_output=True,check=False)
            self.assertEqual(r.returncode,code)
            self.assertEqual(json.loads(r.stdout)["status"],status)
            self.assertEqual(json.loads(r.stdout)["tried"],budget)

    def test_original_v1_report_still_verifies(self):
        report = json.loads((ROOT/"evidence/w3c-comparison.json").read_text())
        self.assertEqual(verify(report, self.left, self.right, 0)["status"],"verified")


if __name__ == "__main__":
    unittest.main()
