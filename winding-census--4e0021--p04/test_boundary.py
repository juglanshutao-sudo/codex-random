import unittest

from boundary_check import measure
from geometry import read_contours


class BoundaryIntegralTest(unittest.TestCase):
    def check(self, raw, expected):
        result = measure(read_contours({"contours": raw}))
        self.assertEqual(result["area_by_winding"], expected)

    def test_partial_overlap_and_retraced_shared_edge(self):
        a = [[0,0],[3,0],[3,2],[0,2]]
        b = [[1,0],[4,0],[4,2],[1,2]]
        self.check([a, b], {"1":"4", "2":"4"})
        self.check([a, b[::-1]], {"1":"2", "-1":"2"})
        self.check([a, a[::-1]], {})

    def test_crossing_and_collapsed_contours(self):
        self.check([[[0,0],[2,2],[0,2],[2,0]]], {"-1":"1", "1":"1"})
        self.check([[[2,2],[2,2],[2,2]]], {})
        self.check([[[0,0],[2,0],[3,0],[1,0]]], {})

    def test_translated_oblique_signed_area(self):
        self.check([[["1/3",0],["4/3",1],["7/3",0]]], {"-1":"1"})


if __name__ == "__main__":
    unittest.main()
