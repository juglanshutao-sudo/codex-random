import math
import unittest

from model import filter_series, founder_diversity, simulate, simulate_schedule


class FamilyChecks(unittest.TestCase):
    def test_effective_count_pooling(self):
        structural, effective = founder_diversity([8, 8, 10, 12], [.4, .1, .25, .25])
        self.assertEqual(structural, 3)
        self.assertAlmostEqual(effective, 1 / (.5**2 + 2 * .25**2))

    def test_factorial_matches_registered_cells(self):
        for seed in (0, 4, 79):
            for regime, bg, pulse in (("weak", .64, False), ("pulsed", .58, True)):
                self.assertEqual(simulate(seed, regime, 24), simulate_schedule(seed, bg, pulse, 24))

    def test_matched_background_and_common_preselection(self):
        for bg in (.58, .64):
            on, off = [simulate_schedule(10, bg, p, 24) for p in (True, False)]
            for t in range(24):
                if (t + 1) % 7:
                    self.assertEqual(on.observations[t], off.observations[t])
            for trigger in (None, .5):
                trace = filter_series(on, 10, 96, trigger, measure_families=True)
                old = 96
                for row in trace:
                    self.assertEqual(old, row["founders_before"])
                    self.assertLessEqual(row["effective_founders_before"], old + 1e-10)
                    self.assertGreaterEqual(row["effective_founders_before"], 1 - 1e-10)
                    old = row["founders"]
