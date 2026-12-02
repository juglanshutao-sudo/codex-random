import importlib.util
import unittest
import numpy as np

if importlib.util.find_spec("spacings"):
    import spacings as s
else:
    s = None


class CircleTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(s, "需要可运行的圆周间距实现")

    def test_wrap_zeros_and_rotation(self):
        ticks = np.array([7, 0, 0, 1])
        self.assertEqual(s.gaps(ticks, 8).tolist(), [0, 1, 6, 1])
        for offset in range(8):
            self.assertEqual(s.score((ticks + offset) % 8, 8), 38)
        self.assertEqual(s.score(np.array([3, 3, 3]), 8), 64)

    def test_exact_probability_oracle(self):
        states = s.exact_histogram(4, 4)
        self.assertEqual(states, {4: 24, 6: 144, 8: 28, 10: 56, 16: 4})

    def test_constant_reference(self):
        ref = np.array([4, 4, 4, 4])
        query = np.array([4, 2, 6])
        conservative, randomized = s.tails(ref, query, np.array([0.81, 0.01, 0.99]))
        np.testing.assert_allclose(conservative, [1, 1, .2])
        np.testing.assert_allclose(randomized, [1, 1, .2])
        self.assertEqual(s.tails(ref, [4], np.array([0.]))[1][0], .2)

    def test_wilson_closed_endpoints(self):
        for trials in (25, 4000):
            self.assertEqual(s.wilson(0, trials)[0], 0.0)
            self.assertEqual(s.wilson(trials, trials)[1], 1.0)

    def test_half_tick_wrap(self):
        marks = s.quantize(np.array([-.0625, .0625, .9375, .99999, 1]), 8)
        self.assertEqual(marks.tolist(), [0, 1, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
