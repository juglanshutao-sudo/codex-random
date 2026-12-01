import math
import unittest

from model import response


class LadderTests(unittest.TestCase):
    def test_scale_invariance(self):
        r, c = [33, 80, 750], [0.1, 0.8, 0.05]
        source = response(r, c)
        scaled = response([5*x for x in r], [2*x for x in c])
        self.assertAlmostEqual(scaled.crossing_ns(0.5) / source.crossing_ns(0.5), 10, places=10)

    def test_unequal_single_stage_units(self):
        circuit = response([1200], [3.5])
        self.assertAlmostEqual(circuit.crossing_ns(0.9), 4.2*math.log(10))

    def test_downstream_capacitance_includes_load(self):
        self.assertAlmostEqual(response([100, 900], [0.3, 2.7]).elmore_ns, 2.73)

    def test_invalid_components(self):
        for r, c in (([], []), ([1,2],[1]), ([0],[2]), ([1],[float("nan")]), ([float("inf")], [1])):
            with self.subTest(r=r, c=c), self.assertRaises(ValueError):
                response(r, c)


if __name__ == "__main__":
    unittest.main()
