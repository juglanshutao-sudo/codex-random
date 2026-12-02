import unittest

import numpy as np

from phase_study import phase_grid, sweep


class ShiftedGridTests(unittest.TestCase):
    def test_origin_and_bounds(self):
        grid = phase_grid(10, 1, 2, .1, .4)
        np.testing.assert_allclose(grid, [.1, .15, .25, .35, .4])
        np.testing.assert_array_equal(phase_grid(10, 0, 2, 0., 1.), np.arange(11)/10)

    def test_independent_off_panel_witness(self):
        rows = list(sweep([16], [1000], 4, .05, .95))
        self.assertEqual(len(rows), 4)
        self.assertAlmostEqual(rows[0]["optimism"], .0027346855, places=9)
        self.assertTrue(all(row["optimism"] >= -1e-13 for row in rows))
