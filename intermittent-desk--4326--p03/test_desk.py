import unittest

from forecast import Forecaster, daily_rates, score


class ForecastTests(unittest.TestCase):
    def test_first_sale_and_interval(self):
        # Positive days 3 and 5. After day 5, z=4.4 and interval=2.8.
        state = Forecaster()
        for day in (0, 0, 4):
            state.observe(day)
        self.assertAlmostEqual(state.rates()[0], 4 / 3)
        state.observe(0)
        state.observe(6)
        c, s, avg, zero = state.rates()
        self.assertAlmostEqual(c, 4.4 / 2.8)
        self.assertAlmostEqual(s, 0.9 * c)
        self.assertEqual((avg, zero), (2, 0))

    def test_lookahead(self):
        before = list(daily_rates([2, 0, 0, 2, 4]))
        after = list(daily_rates([2, 0, 0, 99, 8]))
        self.assertEqual(before[:4], after[:4])
        self.assertNotEqual(before[4], after[4])

    def test_zero_and_frozen_origins(self):
        totals = score([0] * 19, warmup=3)
        self.assertTrue(all(r['bias'] == r['week_cost_4'] == 0 for r in totals))
        self.assertTrue(all(r['weeks'] == 2 and r['days'] == 16 for r in totals))
        ledger = []
        score([2, 0, 0, 9, 0, 0, 0, 0, 0, 0], 3, weekly=ledger.append)
        self.assertEqual(ledger[0]['forecast'], 14)
        self.assertEqual(ledger[0]['actual'], 9)
        self.assertEqual(ledger[0]['cost_4'], 5)


if __name__ == '__main__':
    unittest.main()
