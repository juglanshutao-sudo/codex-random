"""PROVE the ICU equivalence classification and reject nearby counterexamples."""
import unittest
from unittest.mock import patch
from layout import build
from verify_icu import Oracle


class OracleTests(unittest.TestCase):
    text = "abc א🙂 ב٣ x"
    def setUp(self):
        self.oracle = Oracle()

    def test_measured_even_and_odd_optimizations(self):
        result = self.oracle.validate("even", self.text, "ltr", [4,8])
        self.assertEqual(result["exact_lines"], 2)
        row, = result["equivalent_lines"]
        self.assertEqual(row["classes"], [5,9,0])  # AN WS L
        self.assertEqual(row["icu_paragraph"], [2,0,0])
        self.assertEqual(row["independently_derived_L1"], [2,0,0])
        self.assertEqual(row["product_line"], [2,0,0])
        self.assertEqual(row["icu_line"], [0,0,0])
        self.assertEqual(row["visual_to_logical"], [8,9,10])
        result = self.oracle.validate("odd", "A \u2067א\u2067גד\u2069ב\u2069 X", "ltr", [5,7])
        row, = result["equivalent_lines"]
        self.assertEqual(row["icu_paragraph"], [3,3])
        self.assertEqual(row["product_line"], [3,3])
        self.assertEqual(row["icu_line"], [1,1])
        self.assertEqual(row["visual_to_logical"], [6,5])

    def test_wrong_order_is_always_rejected(self):
        report = build(self.text, "ltr", [4,8])
        report["lines"][2]["visual_to_logical"] = [9,8,10]
        with patch("verify_icu.build", return_value=report):
            with self.assertRaisesRegex(ValueError, "visual-order-mismatch"):
                self.oracle.validate("wrong order", self.text, "ltr", [4,8])

    def test_wrong_level_is_rejected_even_when_order_or_icu_flat_level_agrees(self):
        for wrong in (0, 3, 4):
            with self.subTest(level=wrong):
                report = build(self.text, "ltr", [4,8])
                report["chars"][8]["line_level"] = wrong
                with patch("verify_icu.build", return_value=report):
                    with self.assertRaisesRegex(ValueError, "normative-level-mismatch"):
                        self.oracle.validate("wrong level", self.text, "ltr", [4,8])


if __name__ == "__main__":
    unittest.main(verbosity=2)
