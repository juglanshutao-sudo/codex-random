"""Independent algebraic references for the V3 estimates."""
import unittest

import numpy as np

from diagnostics import split_power, streams, sync_rows
from quiet_lattice import SIZE


class DiagnosticsTests(unittest.TestCase):
    def test_cross_trial_power(self):
        z = np.array([[1 + 2j, 3j], [-1 + 1j, 0], [1 - 2j, -2j]])
        pairs = [np.vdot(x, y).real for i, x in enumerate(z) for j, y in enumerate(z) if i != j]
        total, coherent, random = split_power(z)
        self.assertAlmostEqual(coherent, np.mean(pairs))
        self.assertAlmostEqual(total, coherent + random)
        self.assertLess(coherent, 0)

    def test_sync_control(self):
        u, v, previous = streams(9342, 3)
        rows = sync_rows(u[:SIZE], v[:SIZE], previous, 3)
        for row in rows:
            if row["source"] == "dc_half":
                expected = 1/12 if row["decoder"] == "synced" else 1/3
                self.assertAlmostEqual(row["theory_error_power"], expected)
                self.assertLess(abs(row["error_power"] - expected), .009)
            elif row["source"] == "dc_0":
                self.assertAlmostEqual(row["theory_error_power"], 1/12)
                self.assertLess(abs(row["error_power"] - 1/12), .003)


if __name__ == "__main__":
    unittest.main()
