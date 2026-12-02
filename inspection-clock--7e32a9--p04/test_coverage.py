import unittest

import coverage_experiment as coverage


class CoverageTests(unittest.TestCase):
    def test_exact_inverse_weights_restore_equal_mass(self):
        self.assertEqual(coverage.estimates(8, [7, 5]), (11 / 6, 2, 2))

    def test_boundary_censors_long_support_entirely(self):
        for horizon in (2, 3):
            self.assertEqual(coverage.estimates(horizon, [10, 0]), (1, 1, None))
        self.assertEqual(coverage.estimates(1, [0, 0]), (None, None, None))

    def test_sparse_correction_may_still_miss_rare_intervals(self):
        self.assertEqual(coverage.estimates(3.001, [10, 0]), (1, 1, 1))

    def test_seed_and_pooling(self):
        first = coverage.simulate((3, 4), 4, 2000, 29381)
        self.assertEqual(first, coverage.simulate((3, 4), 4, 2000, 29381))
        blocked, visible = first["cases"]
        self.assertIsNone(blocked["corrected_full_mean"])
        self.assertEqual(blocked["zero_long_batches"], 4)
        self.assertAlmostEqual(visible["corrected_full_mean"], 2, delta=.1)
        for i, total in enumerate(visible["complete_counts"]):
            self.assertEqual(total, sum(row["complete_counts"][i] for row in visible["batches"]))


if __name__ == "__main__":
    unittest.main()
