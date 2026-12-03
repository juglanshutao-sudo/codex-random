import math
import unittest
from geometry import Shape


def cells(shape, n=7):
    return {(x, y) for y in range(1, n + 1) for x in range(1, n + 1)
            if shape.contains(x, y)}


class Membership(unittest.TestCase):
    def test_one_based_corner_and_closed_boundary(self):
        self.assertEqual(cells(Shape("circle", (1, 1, 1))), {(1, 1), (2, 1), (1, 2)})

    def test_rotated_box_full_width_and_axis(self):
        self.assertEqual(cells(Shape("box", (4, 4, 4, 1, 90))),
                         {(4, y) for y in range(2, 7)})

    def test_oblique_ellipse_axes(self):
        self.assertEqual(cells(Shape("ellipse", (4, 4, 3, 0.5, 45))),
                         {(2, 2), (3, 3), (4, 4), (5, 5), (6, 6)})

    def test_annulus_two_closed_boundaries(self):
        shape = Shape("annulus", (4, 4, 1, 2))
        self.assertEqual(len(cells(shape)), 12)
        self.assertFalse(shape.contains(4, 4))
        self.assertAlmostEqual(shape.area, 3 * math.pi)
