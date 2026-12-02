from decimal import Decimal as D
import unittest

from likelihood import count_pmf, design, matched_rates, risk


class CountLikelihoodTests(unittest.TestCase):
    def test_short_interval_bernoulli_and_dark_source(self):
        self.assertEqual(count_pmf(".23", ".5"), [D(".885"), D(".115")])
        self.assertEqual(count_pmf(".23", 0), [1])
        self.assertEqual(count_pmf(0, 3), [1,0,0,0])

    def test_two_event_case(self):
        # E[N]=0.6 and P(N=2)=0.3²(2-1)²/2.
        self.assertEqual(count_pmf(".3", 2), [D(".445"), D(".51"), D(".045")])

    def test_finite_law_moments(self):
        rate, t = D(".252"), D("15.75")
        pmf = count_pmf(rate, t)
        mean = sum(i*p for i,p in enumerate(pmf))
        variance = sum((i-mean)**2*p for i,p in enumerate(pmf))
        self.assertAlmostEqual(mean, rate*t, places=25)
        self.assertAlmostEqual(variance, rate*t-rate**2*(2*t-1), places=25)

    def test_known_pair_and_degenerate_splits(self):
        low, high = matched_rates(1)
        self.assertEqual(low, high)
        self.assertEqual(design(30, 1)["split_risk"], .5)
        fully_filtered = design(30, .35, open_fraction=0)
        self.assertEqual(fully_filtered["filtered_only_risk"], fully_filtered["split_risk"])
        self.assertEqual(design(30, .35, open_fraction=1)["split_risk"], .5)
        self.assertEqual(risk([D(".4"),D(".6")], [D(".8"),D(".2")]), D(".3"))
