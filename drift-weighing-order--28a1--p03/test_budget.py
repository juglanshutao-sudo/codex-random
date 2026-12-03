from fractions import Fraction as F
import unittest

from budget import compare


class BudgetTests(unittest.TestCase):
    def case(self, **changes):
        return compare(dict({"step":1, "a_delay":"1/4","c1":0,"c2":1,"tolerance":"29/16"}, **changes))

    def test_quadratic_witness_and_inclusive_limit(self):
        report = self.case()
        self.assertEqual([row["replay_bias"] for row in report["candidates"]],
                         [F(29,16),F(61,16),F(125,16),F(253,16)])
        self.assertEqual(report["shortest_within_tolerance"]["m"], 3)
        self.assertIsNone(self.case(tolerance=0)["shortest_within_tolerance"])

    def test_actual_duration_for_both_last_labels(self):
        report=compare(dict(duration=14, a_delay="1/8", c1="-3/5", c2="1/8", tolerance=1))
        for row in report["candidates"]:
            self.assertEqual(row["duration"], 14)
            d=F(1,8)
            nominal_span=14 + (d if row["order"][-1]=="B" else 0)
            self.assertEqual(row["replay_bias"], -F(3,5)*d + F(1,8)*(nominal_span*d+d**2))

    def test_infeasible_order(self):
        result = self.case(step="1/4")
        self.assertIsNone(result["shortest_within_tolerance"])
        self.assertTrue(all(r["status"]=="时刻相撞或倒序" for r in result["candidates"]))

    def test_negative_quadratic(self):
        for row in self.case(c1="2/3",c2="-7/8",a_delay="2/7")["candidates"]:
            d=F(2,7)
            self.assertEqual(row["replay_bias"], F(2,3)*d - F(7,8)*(d*(2**row["m"]-1)+d*d))
