import contextlib
import io
import json
import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from unittest.mock import patch

from audit import audit
from experiment import outcomes, study
from horizon import estimate, infer, upper_bound
from serial import main


class InferenceTest(unittest.TestCase):
    def test_example_and_permutation(self):
        result = infer([3, 14, 15])
        self.assertEqual(result, infer([15, 3, 14]))
        self.assertEqual(result["unbiased_endpoint"], "19")
        self.assertEqual(result["endpoint_interval"], [15, 38])

    def test_no_rounding(self):
        self.assertEqual(estimate(10, 3), F(37, 3))

    def test_singleton_equality_boundary_including_large_integer(self):
        for m in (1, 9, 2**61 + 1):
            self.assertEqual(upper_bound(m, 1), 20 * m - 1)

    def test_census_estimate(self):
        self.assertEqual(estimate(5, 5), 5)
        self.assertGreater(upper_bound(5, 5), 5)  # census status unknown to observer

    def test_invalid_design(self):
        for sample in ([], [3, 3], [-1], [0], [True], [2.5]):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                infer(sample)

    def test_invalid_confidence(self):
        for level in (F(0), F(1), F(-1, 3)):
            with self.assertRaises(ValueError):
                upper_bound(3, 2, level)

    def test_enumeration_oracle(self):
        self.assertEqual(len(audit()), 234)

    def test_gap_multiplicities_independently(self):
        frame = [1, 4, 6, 9, 12]
        direct = Counter(max(s) for s in combinations(frame, 3))
        rows = list(outcomes(frame, 3, 5, 100))
        self.assertEqual(direct, {r["m"]: r["ways"] for r in rows})
        self.assertEqual(sum(r["sampled"] for r in rows), 100)

    def test_missing_tail_observational_equivalence(self):
        # Identical visible frame for a genuine census of 60 and a larger hidden tail.
        _, summaries = study(draws=10)
        row = next(r for r in summaries if (r["scenario"], r["truth"], r["k"]) ==
                   ("first_60_visible", "endpoint", 8))
        self.assertEqual(row["exact_coverage"], 0)
        self.assertEqual(row["exact_corrected_bias"], -40)

    def test_cli_decimal_fraction(self):
        stdout = io.StringIO()
        with patch("sys.argv", ["serial.py", "estimate", "2", "--confidence", ".8"]):
            with contextlib.redirect_stdout(stdout):
                main()
        self.assertEqual(json.loads(stdout.getvalue())["endpoint_interval"], [2, 9])


if __name__ == "__main__":
    unittest.main()
