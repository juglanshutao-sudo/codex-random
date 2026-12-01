import math
import unittest
from clocks import curve
from support_stress import allocation, risk_benchmark

class FollowUpTests(unittest.TestCase):
    def test_nested_caps_preserve_on_time_failures(self):
        data = [(1, 1), (2, 2), (4, 2), (5, 1), (6, 0)]
        uniforms = [.5, .5, .04, .19, .9]
        self.assertEqual(allocation(data, uniforms, 1.0), data)
        self.assertEqual(allocation(data, uniforms, 0), [(1,1),(2,2),(2,0),(2,0),(2,0)])
        at_t5 = [curve(allocation(data, uniforms, q)).at(5).risk for q in (1,.25,.1,0)]
        self.assertEqual(at_t5, [2, 1, 0, 0])

    def test_probability_of_an_empty_risk_set(self):
        mean_risk, p_empty = risk_benchmark(1, .25)
        self.assertAlmostEqual(mean_risk, .25*math.exp(-.355*5))
        self.assertAlmostEqual(p_empty, 1 - mean_risk)
        self.assertEqual(risk_benchmark(48, 0), (0, 1))
