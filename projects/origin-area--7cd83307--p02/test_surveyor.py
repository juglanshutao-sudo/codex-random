import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from area import METHODS, exact_original, exact_stored, inspect_ring
from anchors import anchor_rows, medoid_index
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

    def test_large_exact_json_and_overflow(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"huge.csv"
            path.write_text("x,y\n0,0\n1e2200,0\n0,1e2200\n")
            rows = json.loads(subprocess.check_output([sys.executable, ROOT/"surveyor.py","inspect",path]))
            self.assertEqual(len(rows),len(METHODS))
            self.assertTrue(all(r["status"] == "coordinate_overflow" for r in rows))
            self.assertEqual(rows[0]["original_area"], "5"+"0"*4399)

    def test_matched_control_and_custom_label(self):
        with tempfile.TemporaryDirectory() as folder:
            _, rows = run_survey(folder,[0],(28,32,36,40,52,56))
            self.assertTrue(all(r["verdict"] == "custom grid" for r in rows))
            self.assertEqual(rows[-1]["baseline"],"translated_fsum")
            self.assertEqual(rows[-1]["design"],"post-hoc")
        n=2**54
        ring = [(Q(x),Q(y)) for x,y in ((0,0),(n,0),(0,1),(-1,0),(0,n))]
        by_method = {r["method"]:r for r in inspect_ring(ring)}
        self.assertEqual(by_method["translated"]["arithmetic_drift"],-Q(1,2))
        self.assertEqual(by_method["translated_fsum"]["total_drift"],0)
        self.assertEqual(by_method["local_input"]["total_drift"],0)

    def test_medoid_and_rotation_sensitivity(self):
        n=2**54
        ring=[(Q(0),Q(0)),(Q(n),Q(n)),(Q(n),Q(n+1))]
        rows=list(anchor_rows(ring))
        self.assertEqual([r["total_fail"] for r in rows],[1,0,0])
        self.assertEqual([r["stored_area"] for r in rows],[0,Q(n,2),Q(n,2)])
        self.assertEqual(rows[1]["medoid"],1)
        for family in FAMILIES:
            shape=specimen(family,0)
            for i in range(len(shape)):
                rotated=shape[i:]+shape[:i]
                def distance(point):
                    return sum(abs(x-point[0])+abs(y-point[1]) for x,y in rotated)
                expected=min(rotated,key=lambda pt:(distance(pt),pt))
                self.assertEqual(rotated[medoid_index(rotated)],expected)

    def test_no_anchor_can_recover_spaced_sliver(self):
        n=2**58
        ring = [(Q(0),Q(0)),(Q(n),Q(n+1)),(Q(2*n),Q(2*n+3))]
        for row in anchor_rows(ring):
            self.assertEqual(row["original_area"],Q(n,2))
            self.assertEqual(row["total_fail"],1)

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
