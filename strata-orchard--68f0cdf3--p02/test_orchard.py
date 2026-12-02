import math
import unittest

from orchard import components, design, model, stream_seed, theoretical_ratio


class DesignTests(unittest.TestCase):
    def test_lhs_strata_and_range(self):
        for n, d in [(1, 1), (7, 2), (4, 8), (64, 8)]:
            points = design("lhs", d, n, 3301)
            self.assertEqual(len(points), n)
            for column in zip(*points):
                self.assertTrue(all(0 <= x < 1 for x in column))
                self.assertEqual(sorted(int(x*n) for x in column), list(range(n)))

    def test_repeatable_distinct_streams(self):
        labels = (8, 4, 23)
        seeds = {stream_seed(9, *labels, method) for method in ["iid", "lhs"]}
        self.assertEqual(len(seeds), 2)
        key = stream_seed(9, *labels, "lhs")
        self.assertEqual(design("lhs", 8, 4, key), design("lhs", 8, 4, key))
        self.assertNotEqual(key, stream_seed(9, 8, 4, 24, "lhs"))

    def test_function_values(self):
        a, b = components((0.25, 0.75))
        self.assertAlmostEqual(a, 0)
        self.assertAlmostEqual(b, -0.75)
        self.assertAlmostEqual(model((a, b), 0.5), 2 - 0.75 / math.sqrt(2))
        self.assertEqual(model(components((0.5,) * 8), 1), 2)

    def test_theoretical_endpoints(self):
        self.assertEqual(theoretical_ratio(4, 0), 1/16)
        self.assertEqual(theoretical_ratio(2, 1), 1 + 9/16)
        self.assertAlmostEqual(theoretical_ratio(4, 0.5), (1/16 + 1 + 75/256) / 2)


if __name__ == "__main__":
    unittest.main()
