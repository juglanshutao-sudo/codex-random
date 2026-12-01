import math
import tempfile
import unittest
from pathlib import Path
import importlib.util

class Experiment(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("thermograph"), "missing thermograph implementation")
        import thermograph
        self.tool = thermograph

    def test_two_samples_linear_limit_and_hold(self):
        points = [(0, 5), (12, 11)]
        for method, expected in [('linear', 6), ('pchip', 6), ('hold', 0)]:
            self.assertAlmostEqual(self.tool.estimate(points, method, 8, 0, 12), expected)

    def test_threshold_relative_precision(self):
        h = 8.0
        cold = math.nextafter(h, 0)
        warm = math.nextafter(h, math.inf)
        two_points = [(0, cold), (60, warm)]
        self.assertAlmostEqual(self.tool.estimate(two_points, "pchip", h, 0, 60), 40.0)
        points = [(-20, cold), *two_points, (80, warm)]
        shifted = [(t, y - h) for t, y in points]
        self.assertAlmostEqual(self.tool.estimate(points, "pchip", h, 0, 60),
                               self.tool.estimate(shifted, "pchip", 0, 0, 60))

    def test_strict_plateau_and_clipping(self):
        points = [(0, 8), (2, 8), (6, 12), (10, 8), (14, 8)]
        for method in ['pchip','linear']:
            self.assertAlmostEqual(self.tool.estimate(points, method, 8, 1, 12), 8)
            self.assertAlmostEqual(self.tool.estimate(points, method, 8, 5, 7), 2)
        self.assertEqual(self.tool.estimate(points, 'hold', 8, 0, 14), 4)

    def test_exponential_truth_against_known_crossing(self):
        tr = self.tool.Trace(5, [(0, 10, 11), (10, 30, 5)], 5)
        peak = 11 - 6 * math.exp(-2)
        rising = 5 * math.log(2)
        falling = 10 + 5 * math.log((peak - 5) / 3)
        self.assertAlmostEqual(tr.duration(8, 0, 30), falling-rising)
        self.assertAlmostEqual(tr.at(10), peak)

    def test_oracle_dense_quadrature(self):
        tr = self.tool.wave('double', 7)
        dt = 0.01
        n = 12000
        numerical = sum(tr.at((i+0.5)*dt) > 8 for i in range(n)) * dt
        self.assertAlmostEqual(tr.duration(8, 0, 120), numerical, delta=4*dt)

    def test_invalid_points_and_nonfinite_threshold(self):
        cases = [([],8,0,1), ([(0,0),(0,1)],8,0,1), ([(0,0),(2,1)],float('nan'),0,1),
                 ([(0,0),(2,1)],8,-1,1), ([(0,0),(2,float('inf'))],8,0,1)]
        for pts,h,a,b in cases:
            with self.subTest(pts=pts,h=h,a=a), self.assertRaises(ValueError):
                self.tool.estimate(pts,'pchip',h,a,b)

    def test_hidden_peak(self):
        tr = self.tool.wave("single", 4)
        points = [(i,tr.at(i)) for i in range(0,121,2) if not 20<i<52]
        for method in self.tool.METHODS:
            self.assertEqual(self.tool.estimate(points,method,8,20,52),0)
        self.assertGreater(tr.duration(8,20,52),0)

    def test_identical_observations_and_lower_bound(self):
        pair = self.tool.counterexample(40)
        self.assertEqual(pair["visible_flat"], pair["visible_pulse"])
        self.assertEqual(pair["pulse_min"],20)
        self.assertEqual(pair["minimax_lower_min"],10)

    def test_summary_contains_paired_tests(self):
        with tempfile.TemporaryDirectory() as d:
            result = self.tool.experiment(Path(d))
            self.assertGreater(result["H1"]["n_windows"],0)
            self.assertGreater(result["H2"]["n_windows"],0)
            self.assertEqual(result["H2"]["nonzero_estimates"],0)
            self.assertTrue((Path(d)/"trials.csv").exists())
