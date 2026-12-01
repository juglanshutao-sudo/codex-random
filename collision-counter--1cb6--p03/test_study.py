import unittest
from collections import Counter

from study import FREQUENCIES, ORDERS, Sketch, bucket_map, stream


class SketchTests(unittest.TestCase):
    def test_ties_raise_all_minima(self):
        s = Sketch(2, 3, True)
        s.rows = [[4, 0], [1, 0], [1, 0]]
        s.update((0, 0, 0))
        self.assertEqual(s.rows, [[4, 0], [2, 0], [2, 0]])

    def test_no_collision_single_row(self):
        for conservative in (False, True):
            s = Sketch(2, 1, conservative)
            for key in (0, 1, 0):
                s.update((key,))
            self.assertEqual(s.rows, [[2, 1]])

    def test_all_collide(self):
        for conservative in (False, True):
            s = Sketch(1, 3, conservative)
            for _ in range(7):
                s.update((0, 0, 0))
            self.assertEqual(s.query((0, 0, 0)), 7)

    def test_multiset_unchanged(self):
        truth = dict(enumerate(FREQUENCIES))
        for order in ORDERS:
            self.assertEqual(Counter(stream(41001, order)), truth)

    def test_pointwise_bounds_at_every_prefix(self):
        buckets = bucket_map(41002, 4)
        streams = [Sketch(4, 3, c) for c in (False, True)]
        truth = Counter()
        for key in stream(41002, "shuffled")[:100]:
            truth[key] += 1
            for s in streams:
                s.update(buckets[key])
            for seen in truth:
                std, cu = (s.query(buckets[seen]) for s in streams)
                self.assertLessEqual(truth[seen], cu)
                self.assertLessEqual(cu, std)


if __name__ == "__main__":
    unittest.main()
