from itertools import combinations_with_replacement
from math import hypot
from random import Random
import unittest

from geometry import Path, fit


def oracle(shape, stops):
    """Tiny independent oracle: enumerate chain positions at all possible pool means."""
    path = Path(shape)
    xy = [path.project(p) for p in stops]
    vertices = [path.project(p) for p in shape]
    points = {}
    along = 0.
    for (x,y),(u,v) in zip(vertices,vertices[1:]):
        length = hypot(u-x,v-y)
        dx, dy = (u-x)/length,(v-y)/length
        targets = [(a-x)*dx+(b-y)*dy for a,b in xy]
        distances = {0.,length}
        for i in range(len(targets)):
            for j in range(i+1,len(targets)+1):
                distances.add(max(0.,min(length,sum(targets[i:j])/(j-i))))
        for d in distances:
            points[along+d] = (x+dx*d, y+dy*d)
        along += length
    candidates = [points[k] for k in sorted(points)]
    # Enumerate independently of segment partitions or PAVA.
    return min(sum((xy[i][0]-candidates[j][0])**2+(xy[i][1]-candidates[j][1])**2
                   for i,j in enumerate(indices))
               for indices in combinations_with_replacement(range(len(candidates)),len(stops)))


class ContinuousTests(unittest.TestCase):
    def test_pooled_review_case(self):
        path = Path([(0,0),(0,.01)])
        _, fitted = fit(path,[(0,.008),(0,.002)])
        self.assertAlmostEqual(fitted[0].along,555.9754,places=3)
        self.assertAlmostEqual(fitted[0].along, fitted[1].along)
        self.assertAlmostEqual(sum(p.error**2 for p in fitted),222558.226,places=2)

    def test_global_optimum(self):
        rng = Random(2601)
        for _ in range(40):
            shape = [(0,0),(.001,.002),(.002,-.001)]
            stops = [(rng.uniform(-.001,.003),rng.uniform(-.002,.003)) for _ in range(4)]
            _, got = fit(Path(shape),stops)
            self.assertTrue(all(a.along <= b.along+1e-8 for a,b in zip(got,got[1:])))
            self.assertAlmostEqual(sum(p.error**2 for p in got),oracle(shape,stops),places=5)
