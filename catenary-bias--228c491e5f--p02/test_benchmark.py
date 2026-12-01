import json
import subprocess
import sys
import unittest


class IndependentStatics(unittest.TestCase):
    def test_refined_roots_and_reference_rounding(self):
        result = subprocess.run([sys.executable, "benchmark.py"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(len(data["published_cases"]), 2)
        for row in data["published_cases"]:
            self.assertLess(abs(row["sag_deficit_m"] - row["published_deficit_m"]), row["rounding_m"])
        self.assertEqual(len(data["crossovers"]), 4)
        for row in data["crossovers"]:
            self.assertLess(abs(row["rk4_128"] - row["analytic"]), 1e-9)
            self.assertLess(abs(row["rk4_128"] - row["analytic"]), abs(row["rk4_16"] - row["analytic"]))

