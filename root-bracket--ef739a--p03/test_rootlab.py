import unittest
from fractions import Fraction

from rootlab import Q, compare, rational


class ConditionTests(unittest.TestCase):
    def test_real_to_complex(self):
        row = compare([Q(3,4),Q(5,4)], [Q(1,8),Q(0)])
        self.assertEqual(row["status"], "complex_pair")
        self.assertEqual(row["intervals"], [])

    def test_exact_merger(self):
        row = compare([Q(3,4),Q(5,4)], [Q(1,16),Q(0)])
        self.assertEqual(row["intervals"], [{"lo":"1","hi":"1","multiplicity":2}])

    def test_motion_bounds_and_prediction(self):
        # P=(x−2)(x−4), Δp=−3. The perturbed roots are exactly 1 and 5.
        row = compare([Q(4),Q(2)], [Q(-3),Q(0)])
        self.assertEqual([p["predicted_shift"] for p in row["pairs"]], ["-3/2","3/2"])
        self.assertEqual([float(p["motion_midpoint"]) for p in row["pairs"]], [-1,1])
        self.assertTrue(all(p["beats_no_motion"] for p in row["pairs"]))

    def test_model_not_defined_at_multiple_root(self):
        row = compare([Q(1)]*3, [-Q(1,64),Q(0),Q(0)])
        self.assertEqual(row["status"], "multiple_start")
        self.assertEqual(row["intervals"], [{"lo":"5/4","hi":"5/4","multiplicity":1}])

    def test_stationary_root(self):
        row = compare([Q(0),Q(1)], [Q(0),Q(1,100)])
        self.assertIsNone(row["pairs"][0]["relative_error_upper"])

    def test_exact_input(self):
        self.assertEqual(rational("0.1"), Q(1,10))
        with self.assertRaises(ValueError):
            rational(0.1)


if __name__ == "__main__":
    unittest.main()
