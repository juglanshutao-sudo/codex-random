"""Checks independent of the simulation formula, including saved-grid replay."""
import csv
import gzip
from pathlib import Path
import tempfile
import unittest

import numpy as np

from crossover import Design, estimates, period_means, read_trial


class Contrasts(unittest.TestCase):
    def test_known_four_cells_and_allocation(self):
        # θ=2, π=3, c_A=−2 and c_B=2; deterministic outcomes with distinct intercepts.
        v = estimates([50, 53, 52, 55], 3, 1)
        self.assertEqual(v, {"paired": 0, "first": 2, "pooled": 1.5})

    def test_label_swap_reverses_direction(self):
        y = [50, 53, 52, 55]
        orig = estimates(y, 3, 7)
        swap = estimates(y[2:] + y[:2], 7, 3)
        for name in orig:
            self.assertEqual(swap[name], -orig[name])

    def test_second_period_common_shift(self):
        y = np.array([46, 51, 47, 48])
        for label in ("first", "paired"):
            self.assertEqual(estimates(y, 2, 6)[label], estimates(y+[0, 9, 0, 9], 2, 6)[label])

    def test_zero_noise(self):
        d = Design(3, 1, delta=-4, person_sd=0, error_sd=0)
        vals = estimates(period_means(d, 50, 9), d.ab, d.ba)
        np.testing.assert_array_equal(vals["paired"], 0)
        np.testing.assert_array_equal(vals["first"], 2)

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname)/"input.csv"
            for rows in ("x,AB,1,2\nx,BA,3,4", "x,BA,nan,1", "x,BC,1,2",
                         "x,BA,1,", "x,AB,1,2"):
                path.write_text("id,sequence,period1,period2\n"+rows)
                with self.assertRaises(ValueError):
                    read_trial(path)

    def test_numerical_equality_boundary(self):
        for a,b in [(12,12),(48,48),(72,24)]:
            d = Design(a,b)
            boundary = d.theory()["equal_mse_abs_delta"]
            curves = Design(a,b,delta=boundary).theory()
            self.assertAlmostEqual(curves["paired_mse"], curves["first_mse"])

    def test_rebuild_saved_grid_without_estimate_functions(self):
        root = Path(__file__).parent/"results"
        with gzip.open(root/"period-means.csv.gz", "rt") as raw:
            all_rows = np.loadtxt(raw, delimiter=",", skiprows=1)
        self.assertEqual(all_rows.shape, (30000,6))
        with (root/"grid.csv").open() as file:
            grid = list(csv.DictReader(file))
        self.assertEqual(len(grid), 21)
        for cell in grid:
            n, delta = 2*int(cell["ab"]), float(cell["delta"])
            _, reps, a1, b2, b1, a2 = all_rows[all_rows[:,0] == n].T
            np.testing.assert_array_equal(reps, np.arange(1,10001))
            period1 = b1 - a1
            period2 = (b2+delta/2) - (a2-delta/2)
            paired_err = (period1+period2)/2 - 2.
            first_err = period1-2.
            for key, expected in (("paired_emp_bias",paired_err.mean()),
                                  ("first_emp_bias",first_err.mean()),
                                  ("paired_emp_variance",paired_err.var(ddof=1)),
                                  ("paired_emp_mse",np.mean(paired_err**2)),
                                  ("first_emp_mse",np.mean(first_err**2)),
                                  ("gap_mcse",np.std(paired_err**2-first_err**2,ddof=1)/100)):
                self.assertAlmostEqual(float(cell[key]), expected, places=10)


if __name__ == "__main__":
    unittest.main()
