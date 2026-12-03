"""Regression probes from the independent V1 reviews."""
import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import experiment

ROOT = Path(__file__).resolve().parent


class EvidenceTests(unittest.TestCase):
    def test_mutated_cyclic_group_rejected_before_csv(self):
        real = experiment.analyze
        for wrong_group in ({"free_rank": 0, "torsion_orders": [2]},
                            {"free_rank": 0, "torsion_orders": [2,2]},
                            {"free_rank": 1, "torsion_orders": [4]}):
            def corrupt(data, primes):
                result = real(data, primes)
                if data["boundaries"][1] == [[4]]:
                    result["integral"][1] = wrong_group
                return result
            with tempfile.TemporaryDirectory() as tmp, patch.object(experiment, "analyze", corrupt):
                with self.assertRaisesRegex(ArithmeticError, "degree 4"):
                    experiment.sweep(120, [2,3,5,7], Path(tmp))
                self.assertEqual(list(Path(tmp).glob("*.csv")), [])

    def test_large_delta_and_factors_round_trip(self):
        size = 10**1500
        data = {"cells": [3,3], "boundaries": [[[size,0,0],[0,size,0],[0,0,size]]]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "large.json"
            path.write_text(json.dumps(data))
            run = subprocess.run([sys.executable, "-B", str(ROOT/"shadow.py"), str(path),
                                  "--primes", "2", "--json"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        boundary = json.loads(run.stdout, parse_int=Decimal)["results"][0]["boundaries"][0]
        self.assertEqual(boundary["smith_factors"], [size]*3)
        self.assertEqual(boundary["determinantal_divisors"], [1,size,size**2,size**3])

    def test_coefficient_digits_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "matrix.json"
            for digits, status in ((2000,0),(2001,2)):
                path.write_text('{"cells":[1,1],"boundaries":[[[-'+'9'*digits+']]]}')
                run = subprocess.run([sys.executable, "-B", str(ROOT/"shadow.py"), str(path),
                                      "--json"], capture_output=True, text=True)
                self.assertEqual(run.returncode, status, run.stderr)
                if status == 2:
                    self.assertIn("2000 decimal digits",run.stderr)
                    self.assertEqual(run.stdout,"")
                    self.assertNotIn("Traceback",run.stderr)
                else:
                    result = json.loads(run.stdout, parse_int=Decimal)["results"][0]
                    self.assertEqual(result["boundaries"][0]["smith_factors"], [10**2000-1])


if __name__ == "__main__":
    unittest.main()
