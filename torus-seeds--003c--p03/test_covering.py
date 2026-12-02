import math
import unittest
from itertools import product

from covering import covering_radius


class ContinuousCoverTests(unittest.TestCase):
    def test_known_lattices_and_periodic_translation(self):
        for n in (1, 2, 3, 4):
            points = [((i/n + .89) % 1, (j/n + .97) % 1) for i, j in product(range(n), repeat=2)]
            radius, (x, y) = covering_radius(points)
            self.assertAlmostEqual(radius, math.sqrt(2)/(2*n), places=10)
            distances = [math.hypot(min(abs(x-a), 1-abs(x-a)), min(abs(y-b), 1-abs(y-b)))
                         for a,b in points]
            self.assertAlmostEqual(min(distances), radius, places=10)
