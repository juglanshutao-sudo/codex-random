import csv
from pathlib import Path
import unittest

import calibridge
from decompose import analyze, components, monotone_floor


class DecompositionTests(unittest.TestCase):
    def test_perfectly_calibrated_constant_loses_resolution(self):
        mass, truth = calibridge.law("stable", True)
        row = components([0.5] * len(truth), mass, truth)
        self.assertAlmostEqual(row["reliability"], 0)
        self.assertAlmostEqual(row["lost_resolution"], 0.029982153480071395)
        self.assertAlmostEqual(row["regret"], row["lost_resolution"])

    def test_unequal_weights_and_noncontiguous_tied_forecasts(self):
        row = components([.5, .25, .5], [.1, .7, .2], [.8, .25, .2])
        # At p=.5, the conditional mean is .4, so its group reliability is .003.
        self.assertAlmostEqual(row["reliability"], .003)
        self.assertAlmostEqual(row["lost_resolution"], .024)
        self.assertAlmostEqual(row["regret"], .027)

    def test_folded_oracle_lower_bound_from_single_pooled_block(self):
        mass, truth = calibridge.law("folded", True)
        expected = 10*11*.6**2 / (21*41)
        self.assertAlmostEqual(monotone_floor(mass, truth), expected)
        mass, truth = calibridge.law("tail_shift", True)
        self.assertAlmostEqual(monotone_floor(mass, truth), 0)

    def test_same_960_risks_as_primary_trials(self):
        main = Path(__file__).resolve().parents[1] / "evidence" / "main"
        with (main / "trials.csv").open() as stream:
            expected = {(r["scenario"],int(r["n_fit"]),int(r["seed"]),r["method"]):float(r["regret"])
                        for r in csv.DictReader(stream)}
        for r in analyze(main):
            key = (r["scenario"],r["n_fit"],r["seed"],r["method"])
            if r["method"] in calibridge.METHODS:
                self.assertAlmostEqual(r["regret"], expected.pop(key), places=13)
        self.assertFalse(expected)
