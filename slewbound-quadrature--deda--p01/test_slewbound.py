import json
import subprocess
import sys
import unittest
from fractions import Fraction


def run_cli(rows, floor=0, ceiling=1, slew=1):
    return subprocess.run(
        [sys.executable, "slewbound.py", "-", "--floor", str(floor),
         "--ceiling", str(ceiling), "--slew", str(slew)],
        input="time,rate\n" + rows, text=True, capture_output=True,
    )


class ExactBounds(unittest.TestCase):
    def result(self, *args, **kwargs):
        result = run_cli(*args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_hidden_plateau(self):
        data = self.result("0,0\n4,0\n")
        self.assertEqual([data[k] for k in ("lower", "upper", "midpoint")], ["0", "3", "3/2"])
        self.assertEqual(data["gaps"][0]["upper_curve"], [["0", "0"], ["1", "1"], ["3", "1"], ["4", "0"]])

    def test_signed_exact_clock(self):
        data = self.result("1000000000000000000,-1\n1000000000000000000.1,-0.9\n", -2, 1)
        self.assertEqual(data["lower"], "-19/200")
        self.assertEqual(data["lower"], data["upper"])

    def test_zero_slew(self):
        data = self.result("1,2\n3,2\n5,2\n", 2, 2, 0)
        self.assertEqual((data["lower"], data["width"]), ("8", "0"))

    def test_budget(self):
        data = self.result("0,0\n2,0.5\n3,1\n")
        self.assertEqual(sum(Fraction(g["width"]) for g in data["gaps"]), Fraction(data["width"]))

    def test_invalid_rational_parameter(self):
        result = run_cli("0,0\n1,0\n", slew="1/0")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_wrong_slew_can_escape_detection(self):
        data = self.result("0,0\n4,0\n", slew=0)
        # A hidden triangular pulse of height 1 has area 2 and violates the supplied limit.
        self.assertLess(Fraction(data["upper"]), 2)
        self.assertEqual(data["width"], "0")

    def test_dense_global_constraints(self):
        from slewbound import solve
        samples = [(0,0), (2,1), (5,0), (6,-1)]
        data = solve(samples, -1, 2, 1)
        # Global cone oracle consults every sample, independently of the local tent code.
        mesh = [Fraction(i, 20) for i in range(121)]
        for side, limit, reduce, sign in [("upper", 2, min, 1), ("lower", -1, max, -1)]:
            y = [reduce([limit] + [a+sign*abs(t-u) for u,a in samples]) for t in mesh]
            integral = (sum(y) - (y[0]+y[-1])/2)/20
            self.assertEqual(integral, data[side])

    def test_bad_inputs(self):
        for rows, extra, error in [
            ("0,0\n0,1\n", (), "increasing"),
            ("0,0\n0.1,1\n", (), "slew"),
            ("0,0\n1,2\n", (), "range"),
            ("0,0\n", (), "two"),
            ("0,NaN\n1,1\n", (), "row 2"),
            ("0,0,0\n1,1\n", (), "row 2"),
            ("0,0\n1,0\n", (2, 1), "floor"),
            ("0,0\n1,0\n", (0, 1, -1), "slew"),
        ]:
            with self.subTest(rows=rows, extra=extra):
                result = run_cli(rows, *extra)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
