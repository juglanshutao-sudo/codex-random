import csv
import math
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from archive import reopen
from inventory import InputError, TREE_FIELDS, estimate
from sensitivity import analyze, compare_with_padding


class SensitivityTest(unittest.TestCase):
    def setUp(self):
        self.field = reopen(BASE / "evidence/field.json")

    def test_reported_ranges_match_reimport_of_both_endpoints(self):
        # At 75% grade the slope line is exactly 5/4 of the horizontal line.
        # Move the original measurement 0.125 slope ft or 0.1 horizontal ft.
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "endpoint.csv"
            with (BASE / "examples/trees.csv").open() as stream:
                original = list(csv.DictReader(stream))
            for policy in ("half", "in", "out"):
                field = estimate(BASE / "examples/points.csv", BASE / "examples/trees.csv", policy)
                results = analyze(field, "0.1")
                for endpoint, direction in [("all_far", 1), ("all_near", -1)]:
                    with path.open("w", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=TREE_FIELDS)
                        writer.writeheader()
                        for t in original:
                            row = dict(t)
                            if row["distance_ft"]:
                                length = Fraction(row["distance_ft"])
                                change = Fraction(1, 8) if row["basis"] == "slope" else Fraction(1, 10)
                                row["distance_ft"] = str(float(length + change * direction))
                            writer.writerow(row)
                    adjusted = estimate(BASE / "examples/points.csv", path, policy)["stand"]
                    for m in ("ba_ft2_ac", "tpa"):
                        self.assertAlmostEqual(results[endpoint][m], adjusted[m])

    def test_zero_fixed_and_full_band(self):
        for field in [self.field, reopen(BASE / "evidence/clemson.json")]:
            zero = analyze(field, "0")
            self.assertEqual(zero["all_near"], zero["current"])
            self.assertEqual(zero["all_far"], zero["current"])
            self.assertEqual(zero["remeasure"], [])
        fixed = analyze(reopen(BASE / "evidence/clemson.json"), "5000")
        self.assertEqual((fixed["measured_trees"], fixed["prism_only_trees"]), (0, 5))
        self.assertEqual(fixed["all_far"], fixed["all_near"])
        full = analyze(self.field, "5000")
        self.assertEqual(len(full["remeasure"]), 4)
        order = [(r["point"], r["tree"]) for r in full["remeasure"]]
        self.assertEqual(order[0], ("R02", "01"))  # BAF 20 comes first
        self.assertAlmostEqual(full["all_far"]["ba_ft2_ac"], 20 / 3)
        self.assertAlmostEqual(full["all_near"]["ba_ft2_ac"], 70 / 3)

    def test_half_weight_at_endpoint_and_sum_of_spans(self):
        res = analyze(self.field, ".1")
        cand = res["remeasure"]
        self.assertEqual([(c["tree"], c["far_weight"], c["near_weight"]) for c in cand],
                         [("02", 0, 1), ("01", 0.5, 1)])
        for m, span in [("ba_ft2_ac", "stand_ba_span_ft2_ac"), ("tpa", "stand_tpa_span")]:
            self.assertAlmostEqual(sum(c[span] for c in cand), res["all_near"][m] - res["all_far"][m])
        self.assertAlmostEqual(res["all_near"]["ba_ft2_ac"], 20)
        self.assertAlmostEqual(res["all_far"]["ba_ft2_ac"], 15)

    def test_exact_sign_at_zero_and_irrational_distances(self):
        self.assertEqual(compare_with_padding(Fraction(4), Fraction(0), Fraction(2)), 0)
        for h in (Fraction(7, 3), Fraction(0), Fraction(1, 7)):
            for r in (Fraction(9, 2), Fraction(2), Fraction(5, 9)):
                for e in (Fraction(3, 20), Fraction(0), Fraction(3)):
                    raw = math.sqrt(r) - math.sqrt(h) - float(e)
                    self.assertEqual(compare_with_padding(r, h, e), 1 if raw > 0 else -1)

    def test_invalid_error_and_protected_input(self):
        for raw in ("-0.001", "nan", "1e10"):
            with self.assertRaises(InputError):
                analyze(self.field, raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "field.json"
            original = (BASE / "evidence/field.json").read_bytes()
            path.write_bytes(original)
            result = subprocess.run([sys.executable, "-B", str(BASE / "tally.py"), "sensitivity",
                                     str(path), "--horizontal-error-ft", "0.1", "--output", str(path)],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(path.read_bytes(), original)
