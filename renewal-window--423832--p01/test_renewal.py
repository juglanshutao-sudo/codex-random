import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import numpy as np

import renewal as rw


class WindowTests(unittest.TestCase):
    def test_pilot_and_endpoint_conventions(self):
        x=rw.observe({"width":8,"windows":[[0,2,7],[],[3,8],[0,8],[5]]})
        self.assertEqual(x["event_count"],6)
        self.assertEqual(x["empty"],1)
        self.assertAlmostEqual(x["exposure_count"],40/6)
        self.assertEqual(x["complete_gap_histogram"],{2:1,5:2,8:1})
        self.assertAlmostEqual(x["corrected"],float((F(2,7)+F(10,4)+8)/(F(1,7)+F(2,4)+1)))
        self.assertEqual(rw.theoretical_targets(rw.MODELS[1],10)["complete"],2.75)

    def test_empty_and_invalid_windows(self):
        self.assertIsNone(rw.observe({"width":8,"windows":[[],[0]]})["exposure_count"])
        self.assertIsNone(rw.observe({"width":8,"windows":[[8]]})["corrected"])
        for ticks in [[0,0],[-1,3],[11],[3,2],[True]]:
            with self.assertRaises(ValueError):
                rw.observe({"width":8,"windows":[ticks]})

    def test_every_integer_phase_of_periodic_three(self):
        data={"width":7,"windows":[[0,3,6],[1,4,7],[2,5]]}
        estimates=rw.observe(data)
        for m in ("complete","corrected","exposure_count"):
            self.assertAlmostEqual(estimates[m],3)
        m=rw.Model("three",(3,),(1.,))
        obs,counts=rw.simulate(m,7,10,16,np.random.default_rng(44))
        self.assertTrue(np.all(obs["point_oracle"]==3))
        self.assertTrue(np.allclose(obs["corrected"],3))
        self.assertTrue(np.all((counts>=32)&(counts<=48)))

    def test_large_integer_gap_does_not_wrap(self):
        gap = 2**62
        values = rw.observe({"width": gap, "windows": [[0, gap]] * 2})
        for key in ("complete", "corrected", "exposure_count"):
            self.assertEqual(values[key], gap)

    def test_exact_law(self):
        exact=rw.signature_law({3:F(1)},4)
        self.assertEqual(exact,{(0,3):F(1,3),(1,4):F(1,3),(2,):F(1,3)})
        self.assertEqual(rw.witness(8)["total_variation"],"0")
        self.assertNotEqual(rw.witness(20)["total_variation"],"0")

    def test_first_separation_reveals_observations(self):
        self.assertIsNone(rw.first_distinguishing_width(19)["first_distinguishable"])
        result = rw.first_distinguishing_width(20)
        self.assertEqual(result["first_distinguishable"], 20)
        row = result["evidence"]
        self.assertEqual(row["best_equal_prior_accuracy"], "18/35")
        for key, relation in (("favors_A", 1), ("favors_B", -1)):
            example = row[key]
            self.assertGreater(relation * (F(example["mass_A"]) - F(example["mass_B"])), 0)

    def test_replay_and_committed_results(self):
        evidence=Path(__file__).resolve().parent/"evidence"
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)
            rw.study(out,400,96,rw.SEED)
            for name in ("summary.csv","replicates.csv"):
                self.assertEqual((out/name).read_bytes(),(evidence/name).read_bytes())
            report=json.loads((out/"run.json").read_text())
            self.assertTrue(all(h["supported"] for h in report["hypotheses"]))


if __name__=="__main__":
    unittest.main()
