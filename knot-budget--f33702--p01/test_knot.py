import itertools
import unittest
from fractions import Fraction as F

import core


def score(points, knots):
    """Independent barycentric interpolation, followed by a scan over all raw samples."""
    errors = [F(0)]
    for left, right in zip(knots, knots[1:]):
        x0, y0 = points[left]
        x1, y1 = points[right]
        for x, y in points[left:right + 1]:
            value = ((x1-x)*y0 + (x-x0)*y1) / (x1-x0)
            errors.append(abs(value-y))
    return max(errors)


def subsets(n):
    for k in range(n-1):
        for inner in itertools.combinations(range(1,n-1), k):
            yield (0, *inner, n-1)


class Accuracy(unittest.TestCase):
    def test_four_point_witness(self):
        points = tuple(zip(map(F, range(4)), map(F, [0,0,3,3])))
        self.assertEqual(core.greedy(points, F(1)), (0,1,2,3))
        self.assertEqual(core.optimal(points, F(1)), (0,3))
        curve = core.frontier(points, 4)
        self.assertEqual([score(points, knots) for knots in curve], [1,1,0])
        self.assertEqual(curve[1], (0,3))

    def test_both_objectives_against_subsets(self):
        times = tuple(map(F, (0,1,3,4,8)))
        for values in itertools.product((F(-1),F(0),F(1)), repeat=5):
            pts = tuple(zip(times, values))
            reference = [(knots,score(pts, knots)) for knots in subsets(len(pts))]
            for eps in (F(0), F(1,3), F(1)):
                answer = core.optimal(pts,eps)
                self.assertLessEqual(score(pts,answer),eps)
                self.assertEqual(len(answer), min(len(s) for s,e in reference if e<=eps))
                self.assertLessEqual(score(pts,core.greedy(pts,eps)),eps)
            for k, s in enumerate(core.frontier(pts,5),2):
                self.assertLessEqual(len(s),k)
                self.assertEqual(score(pts,s),min(e for d,e in reference if len(d)<=k))

    def test_hull_table_matches_direct_irregular_fraction_residuals(self):
        import random
        rng = random.Random(32)
        for size in (2, 5, 17, 41):
            xs = [F(i*i+2*i, 31) for i in range(size)]
            ys = [F(rng.randint(-10, 10), rng.randrange(1, 9)) for _ in xs]
            wide = [F(i*i, (1 << (260+i)) + 1) for i in range(size)]
            for points in (list(zip(xs, ys)), list(zip(xs, wide)), [(x, x*3/2 - 7) for x in xs]):
                costs = core.shortcut_costs(points)
                for left in range(size-1):
                    for right in range(left+1, size):
                        self.assertEqual(costs[left][right], score(points, (left,right)))

    def test_singleton(self):
        pts = [(F(8),F(1))]
        self.assertEqual(core.optimal(pts,F(0)),(0,))
        self.assertEqual(core.greedy(pts,F(0)),(0,))
        self.assertEqual(core.frontier(pts,1),[(0,)])
