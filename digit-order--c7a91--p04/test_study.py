import itertools
import tempfile
import unittest
from pathlib import Path

import numpy as np

from quadrature import WEIGHTS, designs, evaluate, exact_iid_rmse, paired_intervals, sample_rows
from study import FIELDS, load_errors, verdict, write_csv


class StudyTests(unittest.TestCase):
    def test_analytic_first_and_second_moments(self):
        # A two-point Gauss rule integrates each quadratic coordinate exactly.
        nodes = (1 + np.array([-1, 1])/np.sqrt(3))/2
        grid = np.array(list(itertools.product(nodes, repeat=3)))
        for additive in (False, True):
            vals = evaluate(grid, WEIGHTS[:3], additive=additive)
            self.assertAlmostEqual(vals.mean(), 1)
            self.assertAlmostEqual(vals.var(), 8 * exact_iid_rmse(WEIGHTS[:3],8,additive=additive)**2)

    def test_scrambles_and_prefix_pairing(self):
        a, b = designs(321, 1, 8)
        c, d = designs(321, 1, 7)
        self.assertTrue(np.array_equal(a[:128], c))
        self.assertTrue(np.array_equal(b[:128], d))
        self.assertFalse(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, designs(321, 0, 8)[0]))
        for col in a.T:
            self.assertEqual(len(np.unique((256*col).astype(int))), 256)

    def test_equal_and_reversed_mapping(self):
        rows = list(sample_rows(8,7,[7],7))
        self.assertEqual(rows[1]["early"], rows[1]["reverse"])
        x, _ = designs(8,7,7)
        self.assertAlmostEqual(evaluate(x[:,::-1],WEIGHTS).mean()-1, rows[0]["reverse"])

    def test_paired_interval_for_scaled_rows(self):
        x = np.arange(1, 32)
        arr = np.column_stack([x, 2*x, 4*x])
        np.testing.assert_allclose(paired_intervals(arr, 511, 19, .025),
                                   [[.5, .5], [.25, .25]])

    def test_strict_thresholds(self):
        self.assertEqual(verdict(.5,.75,.75), "inconclusive")
        self.assertEqual(verdict(.76,.8,.75), "contradict")
        self.assertEqual(verdict(.5,.74,.75), "support")

    def test_invalid_raw_grid(self):
        row = next(sample_rows(123, 0, [7], 7))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"raw.csv"
            for rows, reason in (([row], "Missing"), ([row,row], "duplicated"),
                                 ([dict(row,early=float("nan"))], "Nonfinite"),
                                 ([dict(row,n=25)], "Unexpected")):
                write_csv(path, rows, FIELDS)
                with self.assertRaisesRegex(ValueError,reason):
                    load_errors(path)


if __name__ == "__main__":
    unittest.main()
