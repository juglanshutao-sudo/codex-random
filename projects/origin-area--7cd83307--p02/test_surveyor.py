import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from area import METHODS, exact_original, exact_stored, inspect_ring
from experiment import FAMILIES, run_survey, specimen

ROOT = Path(__file__).resolve().parent


class SurveyTest(unittest.TestCase):
    def test_analytic_windings_and_closure(self):
        shape = [(Q(x), Q(y)) for x,y in ((0,0),(4,0),(4,1),(2,1),(2,3),(0,3))]
        for ring, expected in ((shape,8), (shape[::-1],-8), (shape+[shape[0]],8)):
            for record in inspect_ring(ring):
                self.assertEqual(record["original_area"], expected)
                self.assertEqual(float.fromhex(record["estimate_hex"]), expected)
                self.assertEqual(record["sign_match"], 1)

    def test_imported_samples_and_exact_drift(self):
        with (ROOT/"evidence/main/raw.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8*2*11*3*len(METHODS))
        for row in rows:
            original, stored = map(Q,(row["original_area"],row["stored_area"]))
            answer = Q(float.fromhex(row["estimate_hex"]))
            i, a, t = map(Q,(row["input_drift"],row["arithmetic_drift"],row["total_drift"]))
            self.assertEqual((i,a,t), (stored-original,answer-stored,answer-original))
            self.assertEqual(i+a,t)
            self.assertEqual(int(row["total_fail"]), int(abs(t)*100 >= abs(original)))

    def test_input_collapse_recovery(self):
        shift = 2**54
        ring = [(Q(shift+x),Q(shift+y)) for x,y in ((0,0),(1,0),(1,1),(0,1))]
        by_method = {r["method"]:r for r in inspect_ring(ring)}
        for key in METHODS:
            self.assertEqual(by_method[key]["stored_area"], int(key=="local_input"))
            self.assertEqual(by_method[key]["sign_match"], int(key=="local_input"))

    def test_shape_sign_and_oracle_form(self):
        for seed in range(12):
            for family in FAMILIES:
                ring = specimen(family, seed)
                self.assertGreater(exact_original(ring), 0)
                floats = [(float(x),float(y)) for x,y in ring]
                self.assertEqual(exact_stored(floats), exact_original([(Q(x),Q(y)) for x,y in floats]))

    def test_degenerate_relative_error_undefined(self):
        for row in inspect_ring([(Q(0),Q(0)),(Q(1),Q(0)),(Q(2),Q(0))]):
            self.assertEqual(row["total_drift"],0)
            self.assertIsNone(row["total_fail"])
            self.assertEqual(row["sign_match"],1)

    def test_overflow_is_scoped_to_method(self):
        shift = 10**310
        sample = [(Q(shift+x),Q(shift+y)) for x,y in ((0,0),(3,0),(0,2))]
        rows = list(inspect_ring(sample))
        self.assertEqual(rows[0]["status"],"coordinate_overflow")
        self.assertEqual(rows[-1]["total_drift"],0)
        shift = 10**160
        rows = list(inspect_ring([(Q(shift+x),Q(shift+y)) for x,y in ((0,0),(3,0),(0,2))]))
        self.assertEqual(rows[0]["status"],"arithmetic_overflow")
        self.assertEqual(rows[-1]["total_drift"],0)

    def test_normal_entry_points(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)
            bad = path/"bad.csv"
            bad.write_text("x,y\n3,nan\n",encoding="utf8")
            proc = subprocess.run([sys.executable,ROOT/"surveyor.py","inspect",bad],capture_output=True,text=True)
            self.assertEqual(proc.returncode,2)
            self.assertIn("line 2",proc.stderr)
            good = subprocess.check_output([sys.executable,ROOT/"surveyor.py","inspect",ROOT/"examples/parcel.csv"])
            self.assertEqual(json.loads(good)[0]["arithmetic_drift"],"-6")
            count, comparison = run_survey(path,[0],[28])
            self.assertEqual(count,3*2*2*len(METHODS))
            self.assertEqual(comparison[0]["verdict"],"incomplete grid")

if __name__ == "__main__":
    unittest.main()
