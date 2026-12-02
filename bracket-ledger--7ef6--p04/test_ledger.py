import math
import sys
import unittest
from fractions import Fraction

from ledger import METHODS, solve


class LedgerTests(unittest.TestCase):
    def test_exact_points_and_caps(self):
        for method in METHODS:
            for target, allowed in [(0,1),(2,2),(1,3)]:
                seen = []
                def fn(x):
                    seen.append(x)
                    return x-target
                r = solve(fn, 0, 2, method=method, budget=allowed)
                self.assertEqual((r["calls"], len(seen), r["status"]), (allowed,allowed,"exact"))
                self.assertEqual(r["certificate"]["radius"], 0)
            for budget in (1,2):
                r = solve(lambda x:x-1, 0, 2, method=method, budget=budget)
                self.assertEqual((r["status"],r["calls"]), ("budget",budget))
                self.assertEqual(r["certificate"] is None, budget==1)

    def test_width_at_initialization(self):
        for method in METHODS:
            r = solve(lambda x:x-.1, 0, 1, method=method, tolerance=1)
            self.assertEqual((r["status"],r["calls"]), ("width",2))

    def test_decreasing_and_tiny_values(self):
        for method in METHODS:
            r = solve(lambda x:math.copysign(5e-324,.25-x) if x!=.25 else 0.,
                      0,1,method=method, tolerance=.13)
            b = r["certificate"]
            self.assertLessEqual(b["lo"], .25)
            self.assertGreaterEqual(b["hi"], .25)

    def test_adjacent_absolute_width_and_radius(self):
        lo, hi = 1., math.nextafter(1., math.inf)
        for method in METHODS:
            r = solve(lambda x: -1 if x == lo else 1, lo, hi, method=method, tolerance=1e-20)
            self.assertEqual(r["status"],"adjacent_floats")
            self.assertEqual(r["calls"],2)
            self.assertEqual(r["certificate"]["radius"],hi-lo)

    def test_large_interval_and_rounding(self):
        high = sys.float_info.max
        for method in METHODS:
            r = solve(lambda x:x,-high,high, method=method)
            self.assertEqual((r["status"], r["calls"]), ("exact",3))
            self.assertIsNone(r["trace"][1]["bracket"]["width"])
            self.assertEqual(r["trace"][1]["bracket"]["radius"], high)

    def test_zero_outside_target(self):
        # Last two secant samples share a sign and extrapolate to a different zero.
        outputs = iter([-1., 4., -0.8, 0.])
        # Force a second negative sample before escaping using local residuals.
        def function(x):
            return next(outputs)
        r = solve(function,0,1,method="secant")
        self.assertEqual(r["calls"],4)
        # This sequence reaches an interior point. An outside case follows below.
        self.assertEqual(r["status"],"exact")
        values = iter([-1.,4.,3.,0.])
        outside = solve(lambda _:next(values),0,1,method="secant")
        self.assertEqual(outside["status"],"outside_zero")
        self.assertLess(outside["trace"][-1]["x"],0)
        self.assertGreater(outside["certificate"]["width"],0)

    def test_invalid_same_sign_and_failed_calls(self):
        for kwargs in ({"budget":0},{"budget":True},{"tolerance":float("nan")},{"method":"bad"}):
            with self.assertRaises(ValueError):
                solve(lambda x:x,0,1,**kwargs)
        for endpoints in ((2,1),(1,1),(0,math.inf)):
            with self.assertRaises(ValueError):
                solve(lambda x:x,*endpoints)
        self.assertEqual(solve(lambda x:1,0,1)["status"], "same_sign")
        for bad in (lambda x:math.nan, lambda x:1/0):
            r = solve(bad,0,1)
            self.assertEqual((r["status"],r["calls"]), ("evaluation_error",1))
        outputs = iter([-1.,1.,math.inf])
        r = solve(lambda _:next(outputs),0,1)
        self.assertEqual((r["status"],r["calls"]), ("evaluation_error",3))
        self.assertEqual(r["certificate"],r["trace"][1]["bracket"])

    def test_budget_does_not_become_certificate(self):
        r = solve(lambda x:float((3*Fraction.from_float(x)-1)**7),0,2,budget=4)
        self.assertEqual((r["calls"],r["status"]), (4,"budget"))
        self.assertGreater(r["certificate"]["width"],r["tolerance"])
        self.assertTrue(any(e["step"]=="midpoint_progress" for e in r["trace"]))


if __name__ == "__main__":
    unittest.main()
