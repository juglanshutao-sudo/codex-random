import unittest
from oracle import expected_wait


class TransientOracleTests(unittest.TestCase):
    def test_two_customers(self):
        for rate in (.1, 1, 2.7, 10):
            self.assertAlmostEqual(expected_wait(2, 1, rate), rate / (2 * (rate + 1)))

    def test_three_customers(self):
        # With two servers only customer three can wait. Both previous jobs
        # must still be present, then the next completion has mean time 1/2.
        for rate in (.5, 1.0, 19):
            truth = rate / (rate + 1) * rate / (rate + 2) / 6
            self.assertAlmostEqual(expected_wait(3, 2, rate), truth)

    def test_limits(self):
        self.assertEqual(expected_wait(20, 20, 2), 0)
        self.assertEqual(expected_wait(1, 1, 2), 0)
        self.assertAlmostEqual(expected_wait(6, 1, 1e14), 2.5, places=10)
        self.assertLess(expected_wait(160, 2, .01), .001)


if __name__ == "__main__":
    unittest.main()
