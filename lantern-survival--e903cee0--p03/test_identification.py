import itertools
import unittest
from identification import bounds, completions


class CohortBounds(unittest.TestCase):
    def test_extrema_against_all_compatible_small_cohorts(self):
        # With horizon four, replacing a later hidden failure by day six preserves its contribution.
        horizon = 4
        for sample in itertools.product([(0, 0), (2, 0), (2, 1), (4, 0), (5, 1)], repeat=3):
            choices = [([time] if event else range(time + 1, 7)) for time, event in sample]
            totals = {sum(min(t, horizon) for t in latent) for latent in itertools.product(*choices)}
            b = bounds(sample, horizon)
            self.assertEqual((b["lower_total_days"], b["upper_total_days"]), (min(totals), max(totals)))
            self.assertEqual(totals, set(range(min(totals), max(totals) + 1)))

    def test_reobserve_witnesses(self):
        sample = [(2, 1), (2, 0), (4, 1), (6, 0)]
        pairs = list(completions(sample, 5))
        for latent in zip(*pairs):
            observed = [(min(t, c), int(t <= c)) for t, (c, _) in zip(latent, sample)]
            self.assertEqual(observed, sample)
        b = bounds(sample, 5)
        self.assertEqual((b["lower_days"], b["upper_days"]), (3.5, 4.0))

    def test_unsupported_km_has_informative_bounds(self):
        from survival import estimate
        result = estimate([(0, 0), (2, 0)], 4)
        self.assertIsNone(result["km"])
        b = result["cohort_bounds"]
        self.assertEqual((b["lower_days"], b["upper_days"]), (2,4))
