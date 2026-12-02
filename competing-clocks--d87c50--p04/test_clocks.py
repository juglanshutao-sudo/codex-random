import csv
import math
import random
import unittest
from pathlib import Path
from clocks import curve, exact, simulate, SCENARIOS

BASE = Path(__file__).parent

class RiskSetTests(unittest.TestCase):
    def setUp(self):
        with (BASE / "examples/tied.csv").open() as f:
            self.tied = [(float(r["time"]), int(r["cause"])) for r in csv.DictReader(f)]

    def test_hand_computed_simultaneous_events(self):
        fit = curve(self.tied)
        early = fit.at(1)
        final = fit.at(2)
        self.assertEqual((early.risk, final.risk), (5, 2))
        for actual, expected in zip((early.aj, final.aj, final.other, final.survival, final.net),
                                    (0.2, 0.5, 0.2, 0.3, 0.6), strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(fit, curve(list(reversed(self.tied))))

    def test_unknown_tail_and_exhausted_mass(self):
        self.assertIsNone(curve(self.tied).at(2.1).aj)
        self.assertEqual(curve([(1, 1)]).at(9).aj, 1)
        self.assertIsNone(curve([(1, 2)]).at(9).net)
        self.assertEqual(curve([(1, 0)]).at(1).aj, 0)
        self.assertIsNone(curve([(1, 0)]).at(2).aj)

    def test_single_cause_reduces_to_product_limit(self):
        data = [(1, 0), (2, 1), (3, 1), (4, 0), (4, 1)]
        for h in (0, 1, 2, 3, 4):
            s = curve(data).at(h)
            self.assertAlmostEqual(s.aj, s.net)
            self.assertAlmostEqual(s.aj + s.survival, 1)

    def test_uncensored_empirical_incidence(self):
        data = [(1, 1), (1, 2), (2, 2), (3, 1)]
        for h in (0, 1, 2, 3):
            self.assertAlmostEqual(curve(data).at(h).aj,
                                   sum(t <= h and k == 1 for t, k in data)/len(data))

    def test_inputs_and_horizon(self):
        for invalid in ([], [(math.nan, 1)], [(1, 3)], [(-1, 0)]):
            with self.assertRaises(ValueError):
                curve(invalid)
        for h in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                curve(self.tied).at(h)

    def test_seed_draw_order_and_truth(self):
        rng = random.Random(57)
        u = [rng.random() for _ in range(4)]
        observed = simulate("staggered", 57, 1)[0]
        candidates = [(-math.log1p(-u[0])/.12, 1), (-math.log1p(-u[1])/.2, 2),
                      (-math.log1p(-u[2])/.035, 0), (2 if u[3]<.75 else 6, 0)]
        self.assertEqual(observed, min(candidates, key=lambda v:v[0]))
        self.assertAlmostEqual(exact(.12, .2, 5), .2992888057520042)
        self.assertAlmostEqual(exact(.12, 0, 5), -math.expm1(-.6))
        self.assertEqual(tuple(SCENARIOS), ("strong", "weak", "staggered"))

if __name__ == "__main__":
    unittest.main()
