import unittest
from gauge import PaneSampler, quantiles, rank_error


class WindowSemantics(unittest.TestCase):
    def test_full_retention_on_every_suffix(self):
        data = [8, 1, 8, 5, 2, 3, 9, 2, 1, 7, 3, 4, 0, 5, 3]
        for method in ('stratified', 'pooled', 'periodic'):
            sampler = PaneSampler(method, 4, 4, 7, 122)
            for end, value in enumerate(data, 1):
                sampler.add(value)
                for width in range(1, min(end, 7) + 1):
                    points = sampler.active(width)
                    self.assertEqual(sorted(v for v, w in points), sorted(data[end-width:end]))
                    self.assertTrue(all(w == 1 for v, w in points))

    def test_tie_interval_and_missing(self):
        data = [1, 1, 1, 2, 5]
        self.assertEqual(rank_error(data, 1, 50), 0)
        self.assertEqual(rank_error(data, 1, 100), 2/5)
        self.assertEqual(rank_error(data, None, 90), 1)

    def test_weighted_crossing(self):
        self.assertEqual(quantiles([(8, 1), (7, 8), (0, 1)], (10, 50, 90, 99)), [0, 7, 7, 8])
        self.assertEqual(quantiles([], (50, 99)), [None, None])

    def test_boundary_and_state_cap(self):
        for name in ('stratified', 'pooled', 'periodic'):
            s = PaneSampler(name, 16, 4, 29, 59)
            for i in range(300):
                s.add(i)
                if i >= 28:
                    self.assertTrue(all(i-28 <= v <= i for v,w in s.active(29)))
                    self.assertTrue(all(v == i for v,w in s.active(1)))
                    self.assertLessEqual(s.held, 3 * 4)
                    self.assertTrue(s.active(29))
            with self.assertRaises(ValueError):
                s.active(30)
            with self.assertRaises(ValueError):
                s.active(0)
