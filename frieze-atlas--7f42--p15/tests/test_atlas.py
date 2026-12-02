import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from frieze import Invalid, solve, verify

ROOT = Path(__file__).resolve().parents[1]
HEX = json.loads((ROOT/"examples/hexagon.json").read_text())


class AtlasCases(unittest.TestCase):
    def fault(self, expected, func, data):
        with self.assertRaises(Invalid) as caught:
            func(data)
        self.assertEqual(caught.exception.details["error"], expected)
        return caught.exception.details

    def test_sources_agree(self):
        doc = solve(HEX)
        for key in ("quiddity", "diagonals", "rows"):
            self.assertEqual(doc, solve({"vertices": doc["vertices"], key: doc[key]}))
        self.assertEqual(verify(doc), doc)
        self.assertEqual(doc["rows"][3], [1, 3, 3, 1, 3, 3])

    def test_diamond_seam(self):
        doc = solve(HEX)
        doc["rows"][3][-1] += 1
        fault = self.fault("diamond", verify, doc)
        self.assertEqual((fault["row"], fault["index"]), (2, 5))

    def test_triangle(self):
        doc = solve(dict(vertices=["丙", "丁", "己"], diagonals=[]))
        self.assertEqual(doc["certificate"]["ears"], [])
        self.assertEqual(doc["rows"], [[0]*3, [1]*3, [1]*3, [0]*3])

    def test_proof_is_not_tied_to_producer_ear_order(self):
        doc = solve(HEX)
        doc["certificate"] = {"ears": [["C","D","E"],["A","B","C"],["C","E","F"]],
                              "base": ["C","F","A"]}
        verify(doc)
        doc["certificate"]["base"].reverse()
        self.fault("certificate_step", verify, doc)

    def test_crossing_pair_and_duplicates(self):
        labels = list("ABCDE")
        f = self.fault("crossing", solve, dict(vertices=labels, diagonals=[["A","D"],["C","E"]]))
        self.assertEqual(f["pairs"], [["A","D"],["C","E"]])
        for code, pairs in [("duplicate", [["A","C"],["C","A"]]), ("boundary", [["A","E"]]),
                            ("count", []), ("endpoint", [["A", "Z"]])]:
            self.fault(code, solve, dict(vertices=labels, diagonals=pairs))

    def test_degrees_and_shapes(self):
        for code, values in [("adjacent_ears", [1,1,2,2]), ("missing_ear", [2]*4),
                             ("integer", [True,2,1,2]), ("base", [1,3,1,3])]:
            self.fault(code, solve, dict(vertices=list("ABCD"), quiddity=values))
        self.fault("schema", solve, dict(vertices=list("ABC"), quiddity=[1]*3, rows=[]))
        self.fault("label", solve, dict(vertices=list("AAC"), diagonals=[]))
        self.fault("height", solve, dict(vertices=list("ABC"), rows=[]))

    def test_bundle_tampering(self):
        valid = solve(HEX)
        for field, value, code in [("quiddity", [1]*6, "certificate_degrees"),
                                    ("diagonals",[["B","D"],["B","E"],["B","F"]],"certificate_diagonals"),
                                    ("certificate", {"base":["F","E","C"], "ears":[]}, "certificate_length")]:
            doc = copy.deepcopy(valid)
            doc[field] = value
            self.fault(code, verify, doc)
        doc = copy.deepcopy(valid)
        doc["rows"][-1][1] = 1
        self.fault("border", verify, doc)

    def test_cli_file_error_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            result = Path(directory)/"work.json"
            argv = [sys.executable, "-B", str(ROOT/"atlas.py")]
            subprocess.run(argv+["solve", str(ROOT/"examples/hexagon.json"), "-o", str(result)], check=True)
            original = result.read_bytes()
            replay = subprocess.run(argv+["verify", str(result)], capture_output=True, check=True)
            self.assertIn(b"30 unit diamonds", replay.stdout)
            invalid = subprocess.run(argv+["solve", "-", "-o", str(result)], input=b'{"x":1,"x":2}',
                                     capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertEqual(json.loads(invalid.stderr)["error"], "duplicate_field")
            self.assertEqual(result.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
