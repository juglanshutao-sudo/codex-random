import math
import unittest
from fractions import Fraction as F

from geometry import Grid, Ray, trace, midpoint, cell_oracle


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.grid = Grid([2,2,2], [0,0,0], [1,1,1], list(range(8)))

    def check(self, a, b, cells, length, integral):
        ray = Ray(a,b)
        cuts = trace(self.grid,ray)
        self.assertEqual([x.cell for x in cuts], cells)
        self.assertEqual(len(cuts), len(set(x.cell for x in cuts)))
        self.assertAlmostEqual(sum(ray.length(x.stop-x.start) for x in cuts), length)
        oracle = cell_oracle(self.grid,ray)
        self.assertEqual(cuts, oracle)
        value = sum(ray.length(x.stop-x.start) * self.grid.value(x.cell) for x in cuts)
        self.assertAlmostEqual(value, integral)
        reverse = trace(self.grid,Ray(b,a))
        self.assertEqual([x.cell for x in reverse], list(reversed(cells)))
        self.assertEqual([(1-x.stop,1-x.start) for x in reversed(cuts)],
                         [(x.start,x.stop) for x in reverse])

    def test_corner_diagonal(self):
        self.check([-1]*3,[3]*3,[(0,0,0),(1,1,1)],2*math.sqrt(3),7*math.sqrt(3))

    def test_face_ownership(self):
        self.check([0,1,0],[2,1,0],[(0,1,0),(1,1,0)],2,5)
        self.check([0,2,0],[2,2,0],[],0,0)

    def test_tangent_miss_and_degenerate(self):
        for a,b in [([0,0,-1],[0,0,0]), ([3]*3,[4]*3), ([1]*3,[1]*3)]:
            self.check(a,b,[],0,0)

    def test_decimal_near_tie(self):
        e = F(1,10**18)
        ray = Ray([0,e,0],[2,2+e,0])
        cuts = trace(self.grid,ray)
        self.assertEqual(cuts[1].cell,(0,1,0))
        self.assertEqual(cuts[1].stop-cuts[1].start, e/2)

    def test_anisotropic_midpoint(self):
        grid = Grid([2,1,1],[-3,0,0],[4,1,1],[3,5])
        ray = Ray([-4,0,0],[8,0,0])
        self.assertAlmostEqual(midpoint(grid, ray, 2),32)
        self.assertAlmostEqual(midpoint(grid, ray, 1),40)
