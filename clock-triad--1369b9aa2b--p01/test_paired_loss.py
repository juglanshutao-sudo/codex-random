import csv
import io
import json
import math
import statistics
import unittest
from fractions import Fraction
from pathlib import Path

from run import experiment, paired_loss, population
from sensitivity import crossings, sweep

HERE = Path(__file__).parent


class PairedLossRegression(unittest.TestCase):
    def test_frozen_large_common_carrier(self):
        config = json.loads((HERE / "examples/common-carrier.json").read_text())
        buf = io.StringIO()
        clock = experiment(config,csv.writer(buf))["results"][0]["clocks"]["A"]
        self.assertAlmostEqual(clock["analytic"]["loss_delta"],200,places=10)
        self.assertAlmostEqual(clock["loss_delta"],198.00478618753797,places=10)
        self.assertAlmostEqual(clock["loss_delta_se"],2.4032765128781515,places=10)
        self.assertGreater(clock["loss_delta_ci95"][0],190)
        buf.seek(0)
        exact = []
        truth = Fraction(1e-5)**2 + 10**12
        for row in csv.DictReader(buf):
            if row["clock"] == "A":
                hat, base = (Fraction(float(row[k])) for k in ("hat","baseline"))
                delta = float((hat-truth)**2 - (base-truth)**2)
                self.assertTrue(math.isclose(delta,float(row["paired_loss_delta"]),rel_tol=1e-14))
                exact.append(delta)
        self.assertAlmostEqual(statistics.mean(exact),clock["loss_delta"],places=12)

    def test_rounded_absolute_truth_carries_residual(self):
        theory = population([1,0,0],[1e6]*3,96)[0]
        self.assertEqual(theory["truth_residual"],0)
        theory = population([.00001,0,0],[1e6]*3,96)[0]
        h = 1e12 + .125
        b = 1e12 - .125
        # Symmetric around the rounded truth; the hidden term breaks equality.
        self.assertAlmostEqual(paired_loss(h,b,theory),-.5e-10,places=20)

    def test_reference_sweep_no_spurious_grid_zeros(self):
        config = json.loads((HERE / "examples/common-carrier.json").read_text())
        plan = json.loads((HERE / "examples/common-reference.json").read_text())
        group = sweep(config,plan)["results"][0]
        self.assertEqual(group["bracketed_crossings"],{"B":[],"C":[]})
        for cell in group["cells"]:
            self.assertGreater(cell["analytic_delta"],0)
            self.assertGreater(cell["ci95"][0],0)

    def test_small_signs_and_wide_brackets(self):
        scale = 1e-50
        (root,) = crossings([scale,1.7*scale,.8*scale],[0]*3,96,[0,1e6],"B")
        self.assertAlmostEqual(root/scale,.2645158338957959,places=12)


if __name__ == "__main__":
    unittest.main()
