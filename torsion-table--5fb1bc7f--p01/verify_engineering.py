"""Check the supplemental approximation and interval classifier independently."""
import csv
import json
import math
from pathlib import Path
import unittest
import subprocess
import sys
import tempfile

import numpy as np
from scipy.optimize import brentq

from selection import point, supplemental_study

ROOT = Path(__file__).resolve().parent
RATIOS = json.loads((ROOT/"protocol.json").read_text())["grid"]["aspect_ratio"]
K = np.arange(1,1024,2,dtype=float)


def reference_error(r, quantity):
    correction = 192/math.pi**5*np.sum(np.tanh(K*math.pi*r/2)/K**5)
    q = (r-0.63)/(r-correction)
    return q-1 if quantity=="J" else 1/q-1


class Engineering(unittest.TestCase):
    def test_published_approximation_and_limits(self):
        for r, error in [(1,-0.12266359214),(2,-0.00152326935)]:
            candidate = point(r,1,5)["methods"]["green_eq10"]
            self.assertAlmostEqual(candidate["J"]["signed_error"],error,places=9)
            self.assertEqual(candidate["J"]["status"],"outside" if r==1 else "within")
        zero = point(2,0,5)["methods"]["green_eq10"]
        self.assertIsNone(zero["twist"]["signed_error"])
        for torque in (-10,10):
            self.assertEqual(point(2,torque,5)["methods"],point(2,1,5)["methods"])

    def test_continuous_acceptance_regions(self):
        grid = np.linspace(1,32,3101)
        for percent in (5,.002,.01,.1,20):
            study,_ = supplemental_study(RATIOS,1,percent)
            for quantity in ("J","twist"):
                result = study["methods"]["green_eq10"][quantity]
                def distance(r):
                    return abs(reference_error(r,quantity))-percent/100
                differences = np.array([distance(r) for r in grid])
                toggles = np.nonzero(np.signbit(differences[:-1])!=np.signbit(differences[1:]))[0]
                official = result["crossings"]
                self.assertEqual(len(toggles),len(official))
                for idx, boundary in zip(toggles,official):
                    root = brentq(distance,grid[idx],grid[idx+1])
                    left,right = boundary["bracket"]
                    # 512 vs 128 series terms give tiny systematic differences.
                    self.assertLess(abs(root-(left+right)/2),5e-7)
                    self.assertEqual(boundary["direction"],"enter" if differences[idx]>0 else "leave")
                for r, d in zip(grid,differences):
                    reported = any(lo<=r<=hi for lo,hi in result["within_intervals"])
                    self.assertEqual(d<=0,reported)
                if percent==.002:
                    self.assertEqual([c["direction"] for c in official],["enter","leave","enter"])
                    self.assertEqual(len(result["within_intervals"]),2)

    def test_public_engineering_report(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            output = Path(scratch)
            def run(*args):
                return subprocess.run([sys.executable, str(ROOT/"cli.py"), *map(str,args)],
                                      check=True, capture_output=True, text=True)
            run("solve", ROOT/"examples/rectangle.json", "--out", output)
            selected = json.loads((output/"selection.json").read_text())
            green = selected["predictions"]["green_eq10"]
            j = 20 * 10**3/3 * (1-0.63*10/20)
            self.assertAlmostEqual(green["J_mm4"],j)
            self.assertAlmostEqual(green["twist_rad"],1000/(26*j))
            scan = run("sweep", "--tolerance-pct", ".002", "--out", output)
            self.assertIn("∪",scan.stdout)
            with (output/"decisions.csv").open() as file:
                rows = list(csv.DictReader(file))
            keys = {(row["ratio"],row["method"],row["quantity"]) for row in rows}
            self.assertEqual(len(keys),78)
            self.assertEqual(len(rows),len(keys))

    def test_unresolved_domain_and_units(self):
        study,_ = supplemental_study(RATIOS,0,0.01)
        self.assertEqual(study["methods"]["thin_strip"]["J"]["status"],"all_outside")
        self.assertEqual(study["methods"]["green_eq10"]["twist"]["status"],"undefined_zero_torque")
        self.assertIsNone(study["methods"]["green_eq10"]["twist"]["within_intervals"])
        self.assertEqual(study["methods"]["thin_strip"]["J"]["within_intervals"],[])
        study,_ = supplemental_study(RATIOS,2,150)
        self.assertEqual(study["methods"]["thin_strip"]["J"]["within_intervals"],[[1,32]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
