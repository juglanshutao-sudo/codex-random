from fractions import Fraction as F
import unittest

from delta import exact_fold


class CoreTest(unittest.TestCase):
    def test_geometric_and_pole(self):
        self.assertEqual(exact_fold(F(2), F(3,2), F(5,4)), 1)
        self.assertIsNone(exact_fold(F(1), F(2), F(3)))


class AnalysisTest(unittest.TestCase):
    def test_stages_telescope(self):
        from study import analyze
        result = analyze((F(2), F(3, 2), F(5, 4)), F(1, 10**8), F(1))
        shifts = (result[key] for key in ("measurement_shift", "input_rounding_shift", "arithmetic_shift"))
        self.assertEqual(sum(shifts), result["binary_result"] - result["clean_result"])

    def test_perturbation_certificate_extreme_corners(self):
        from itertools import product
        from study import certificate
        triple = (F(0), F(1), F(5))
        radius = F(1, 10)
        bound = certificate(triple, radius)
        for signs in product((-1, 1), repeat=3):
            noisy = [x + s * radius for x, s in zip(triple, signs)]
            self.assertLessEqual(abs(exact_fold(*noisy) - exact_fold(*triple)), bound)
        self.assertIsNone(certificate(triple, F(3, 4)))

    def test_input_rounding_pole(self):
        from study import analyze
        row = analyze((F(1), F(1) + F(1, 2**61), F(1) + F(5, 2**63)), F(0), F(1))
        self.assertIsNotNone(row["clean_result"])
        self.assertEqual(row["binary_status"], "singular")
        self.assertIsNone(row["arithmetic_shift"])

    def test_range_and_unavailable_ratio(self):
        from study import analyze
        huge = F(10**401)
        result = analyze((huge, huge+1, huge+4), F(0), huge+4)
        self.assertEqual(result["binary_status"], "input_overflow")
        self.assertIsNone(result["error_factor"])

    def test_dataset_is_complete(self):
        from study import grid, summarize
        rows = list(grid())
        self.assertEqual(len(rows), 420)
        self.assertEqual(len({(r["family"], r["n"], r["h"]) for r in rows}), 420)
        checks = summarize(rows)["hypotheses"]
        self.assertEqual(checks["H1"]["tested"], 12)
        self.assertEqual(checks["H2"]["tested"], 4)
        for check in checks.values():
            self.assertTrue(check["tested"])
            self.assertEqual(check["passed"], check["tested"])


class CommandTest(unittest.TestCase):
    def test_references_and_trace(self):
        import io
        from cli import trace
        data = list(trace(io.StringIO("# NIST table 3.9.1 input\n0\n1\n3/4\n"), F(0), None))
        self.assertEqual(data[0]["observed_result"], F(4, 5))
        self.assertIsNone(data[0]["raw_error"])
        with self.assertRaisesRegex(ValueError, "at least three"):
            list(trace(io.StringIO("2\n1\n"), F(0), None))
        with self.assertRaisesRegex(ValueError, "line 3"):
            list(trace(io.StringIO("2\n1\nNaN\n"), F(0), None))
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            list(trace(io.StringIO("2\n1\n0\n"), F(-1), None))
