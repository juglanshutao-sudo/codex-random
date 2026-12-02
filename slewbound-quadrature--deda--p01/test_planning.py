from fractions import Fraction as Q
from itertools import product
import json
import subprocess
import sys
import unittest

from slewbound import solve


class IndependentAreaOracle(unittest.TestCase):
    def test_clipped_area_identity(self):
        count = 0
        for a,b,h in product(range(-2,4), range(-2,4), range(1,8)):
            if abs(b-a) > h:
                continue
            trapezoid = Q(h*(a+b),2)
            bulge = Q(h*h-(a-b)**2,4)
            peak, valley = Q(a+b+h,2), Q(a+b-h,2)
            lo = trapezoid-bulge+max(0,-2-valley)**2
            hi = trapezoid+bulge-max(0,peak-3)**2
            # Shift time and use independent rational changes of units.
            sx, sy, offset = Q(5,11), Q(13,7), -Q(6,5)
            samples = [(10**20, sy*a+offset), (10**20+sx*h, sy*b+offset)]
            got = solve(samples, -2*sy+offset, 3*sy+offset, sy/sx)
            self.assertEqual((got["lower"], got["upper"]),
                             tuple(sx*(sy*x+offset*h) for x in (lo,hi)))
            count += 1
        self.assertGreater(count, 200)


class Planning(unittest.TestCase):
    def query(self, budget):
        cmd = [sys.executable, "slewbound.py", "examples/dropout.csv", "--floor", "0",
               "--ceiling", "1", "--slew", "1", "--width-budget", str(budget)]
        return subprocess.run(cmd, text=True, capture_output=True)

    def test_all_three_budget_outcomes(self):
        for budget, expected in [(3,"already_met"),(Q(5,2),"achievable"),(0,"unachievable")]:
            with self.subTest(budget=budget):
                res = self.query(budget)
                self.assertEqual(res.returncode, 0, res.stderr)
                plan = json.loads(res.stdout)["plan"]
                self.assertEqual(plan["status"], expected)
                if expected == "achievable":
                    self.assertEqual(plan["selected_midpoints"], ["4"])
                    self.assertLessEqual(Q(plan["worst_remaining_width"]), budget)

    def test_rank_and_additivity_against_all_distinct_choices(self):
        from itertools import combinations
        from slewbound import budget_plan
        points = [(0,0),(5,0),(9,2),(15,1),(20,3)]
        before = solve(points, 0, 4, 1)
        report = budget_plan(before, 0, 4, 1, Q(91,10))
        gains = report["candidates"]
        for k in range(len(gains)+1):
            possible = []
            for group in combinations(gains, k):
                augmented = sorted(points + [(g["time"],g["worst_rate"]) for g in group])
                after = solve(augmented, 0, 4, 1)["width"]
                self.assertEqual(after, before["width"]-sum(g["guaranteed_gain"] for g in group))
                possible.append(after)
            budget = min(possible)
            plan = budget_plan(before, 0, 4, 1, budget)
            self.assertEqual(len(plan["selected_midpoints"]), k)
            self.assertEqual(plan["worst_remaining_width"], budget)

    def test_zero_slew_forecast(self):
        from slewbound import budget_plan
        d = solve([(0,-2),(2,-2)], -4, -1, 0)
        p = budget_plan(d, -4,-1,0,0)
        self.assertEqual(p["status"], "already_met")
        self.assertEqual(p["candidates"][0]["worst_rate"], -2)

    def test_negative_budget(self):
        res = self.query(-1)
        self.assertEqual(res.returncode, 2)
        self.assertIn("nonnegative", res.stderr)


if __name__ == "__main__":
    unittest.main()
