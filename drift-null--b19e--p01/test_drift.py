import csv
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from drift_null import CADENCE, CONDITIONS, FACTORS, N, SIGMA, estimates, prediction, read_trace
from v0 import phase_variances


class DriftNullChecks(unittest.TestCase):
    def test_published_nbs_deviations(self):
        data = [892, 809, 823, 798, 671, 644, 883, 903, 677]
        for m, adev, hdev in [(1, 91.22945, 70.80607), (2, 85.95287, 85.61487)]:
            stats = estimates(data, m)
            self.assertAlmostEqual(math.sqrt(stats["oavar"]), adev, delta=5e-5)
            self.assertAlmostEqual(math.sqrt(stats["ohvar"]), hdev, delta=5e-5)

    def test_independent_rational_phase_oracle(self):
        values = [9, -4, 7, -8, 0, 3, 1, 5, 9, -2, 7]
        for m in range(1, 4):
            for observed, expected in zip(estimates(values, m).values(), phase_variances(values, m)):
                self.assertAlmostEqual(float(observed), float(expected), places=12)

    def test_noiseless_polynomial_oracle(self):
        t = (np.arange(N) - (N-1)/2)*CADENCE
        for a, q in [*CONDITIONS.values(), (5e-13, 2e-15)]:
            for m in FACTORS:
                for name, observed in estimates(a*t+q*t*t, m).items():
                    truth = prediction(N, CADENCE, 0, a, q, m, name)
                    self.assertTrue(math.isclose(observed, truth, rel_tol=1e-10, abs_tol=1e-28*SIGMA**2))

    def test_last_valid_terms(self):
        self.assertEqual(set(estimates([1, 2, 3, 4, 5], 2)), {"oavar"})
        self.assertEqual(estimates([1, 2, 3, 4, 5, 6], 2)["ohvar"], 0)
        with self.assertRaises(ValueError):
            estimates([1, 2, 3], 2)

    def test_invalid_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"trace.csv"
            for rows in [[(0, 1), (1, 2), (3, 3)], [(0, "nan"), (1, 1)], [(0, 1), (0, 2)]]:
                with path.open("w") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["time_s", "fractional_frequency"])
                    writer.writerows(rows)
                with self.assertRaises(ValueError):
                    read_trace(path)


if __name__ == "__main__":
    unittest.main()
