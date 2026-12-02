from decimal import Decimal
import unittest

from raking import compare


class NumericRangeTests(unittest.TestCase):
    def test_extreme_seed_target_units(self):
        for seed, rows, cols in [
                ([[1e308, 1e-50]], [1e230], [1e230, 1e-128]),
                ([[1e308, 1e-308]], [1.0], [.5, .5]),
                ([[1e308, 1e308]], [1.0], [.5, .5]),
                ([[1e-200, 1e200]], [2e200], [2e-200, 2e200])]:
            with self.subTest(seed=seed):
                output = compare(seed, rows, cols)
                self.assertEqual(output["ipf"]["table"], [cols])
                self.assertEqual(output["ipf"]["status"], "converged")


    def test_truly_unrepresentable_positive_output(self):
        with self.assertRaisesRegex(ValueError, "binary64 output range"):
            compare([[1e-300,1e300],[1e300,1e300]], [1,1], [1,1], max_sweeps=1)

    def test_integer_margins_have_exact_feasibility(self):
        baseline = 10**16
        out = compare([[1,0],[0,1]], [baseline+2, baseline-2], [baseline, baseline])
        self.assertEqual(out["status"], "infeasible")
        self.assertEqual(out["cut"]["deficit"], 2)
        with self.assertRaises(ValueError):
            compare([[1]], [baseline+1], [baseline])


class BoundsTests(unittest.TestCase):
    def test_support_narrows_and_pins_cells(self):
        from bounds import cell_bounds
        b = cell_bounds([[1,1,0],[1,1,1],[0,0,1]], [15,10,5], [8,12,10])
        self.assertEqual(b["minimum"][0], ["3","7","0"])
        self.assertEqual(b["maximum"][0], ["8","12","0"])
        self.assertEqual(b["minimum"][2], ["0","0","5"])
        self.assertEqual(b["maximum"][2], ["0","0","5"])

    def test_decimal_precision_and_infeasibility(self):
        from bounds import cell_bounds
        d = Decimal
        b = cell_bounds([[1,1],[1,1]], [d("0.1"),d("0.2")], [d("0.15"),d("0.15")])
        self.assertEqual(b["minimum"][1], ["1/20","1/20"])
        impossible = cell_bounds([[1,0],[1,1]], [3,7], [2,8])
        self.assertEqual(impossible["cut"]["deficit"], "1")
        with self.assertRaises(ValueError):
            cell_bounds([[1]], [d("0.1")], [d("0.10000000000000000001")])
