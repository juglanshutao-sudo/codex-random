import math
import unittest
from geometry import bounds
from interpreter import compile_source


def measure(body):
    source = "canvas 100 100\npath sample none #000000 2\n" + body + "\nend"
    return bounds(compile_source(source)["events"])


class BoundsTests(unittest.TestCase):
    def test_quadratic_and_cubic_stationary(self):
        quad = measure("M 0 0\nQ 5 20 10 0")["paths"][0]
        self.assertEqual(quad["geometry_box"],[0,0,10,10])
        self.assertEqual(quad["control_box"],[0,0,10,20])
        self.assertEqual(quad["extrema"]["y_max"],{"step":4,"line":4,"t":.5,"device":[5,10]})
        result = measure("M 0 0\nC 0 12 12 12 12 0")
        self.assertEqual(result["geometry_box"],[0,0,12,9])

    def test_two_roots_tiny_and_degenerate(self):
        for magnitude in (1, 1e-250):
            report = measure(f"M 0 0\nC 0 {3*magnitude} 0 {-3*magnitude} 0 0")
            low,high = report["geometry_box"][1::2]
            self.assertAlmostEqual(low/magnitude, -math.sqrt(3)/2)
            self.assertAlmostEqual(high/magnitude, math.sqrt(3)/2)
        self.assertEqual(measure("M 8 3\nC 8 3 8 3 8 3")["geometry_box"],[8,3,8,3])
        self.assertEqual(measure("M 0 0\nC 1 1 2 2 3 3")["geometry_box"],[0,0,3,3])

    def test_ignored_move_and_close_then_continue(self):
        result = measure("M 99 99\nM 0 0\nL 10 10\nZ\nQ 0 20 0 0\nM 88 88")["paths"][0]
        self.assertEqual(result["geometry_box"],[0,0,10,10])
        self.assertEqual(result["drawn_segments"],3)
        self.assertIsNone(measure("M 9 8\nZ")["geometry_box"])

    def test_prefix_and_transformed_control_points(self):
        events = compile_source("canvas 10 10\npath a none #000000 1\nM 0 0\n"
                                "matrix 0 2 -3 0 0 0\nQ 5 4 10 0\nend")["events"]
        self.assertIsNone(bounds(events[:4])["geometry_box"])
        result = bounds(events)["paths"][0]
        self.assertEqual(result["geometry_box"],[-6,0,0,20])
        self.assertEqual(result["extrema"]["x_min"]["step"],5)
        self.assertEqual(result["extrema"]["x_min"]["device"],[-6,10])
