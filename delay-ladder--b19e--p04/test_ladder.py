import math
import unittest

from model import response
from moments import estimate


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

    def test_coincident_time_constants(self):
        r, c = [1, 1e32], [1000, 1e-29]
        # (1+s)^-2 has CDF 1-exp(-t)(1+t), t in ns for this circuit.
        crossing = response(r,c).crossing_ns(0.5)
        self.assertAlmostEqual(1-math.exp(-crossing)*(1+crossing), 0.5, places=11)
        result = estimate(r,c)
        self.assertAlmostEqual(result["gamma_shape"], 2, places=11)
        self.assertAlmostEqual(result["gamma_t50_ns"], crossing, places=11)

    def test_moment_estimate_recovers_single_stage(self):
        data = estimate([330], [1.5])
        self.assertAlmostEqual(data["gamma_t50_ns"], 0.495*math.log(2), places=12)

    def test_invalid_components(self):
        for r, c in (([], []), ([1,2],[1]), ([0],[2]), ([1],[float("nan")]), ([float("inf")], [1])):
            with self.subTest(r=r, c=c), self.assertRaises(ValueError):
                response(r, c)


if __name__ == "__main__":
    unittest.main()
