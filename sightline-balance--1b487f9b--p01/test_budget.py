import math
import random
import unittest

from budget import endpoint_budget
from sightline import ROOT, experiment, load_route
from study import coverage_sweep, geometry_sweep


class UncertaintyBudget(unittest.TestCase):
    def setUp(self):
        self.cfg = load_route(ROOT/"data/route.json")

    def test_interpolation_weights(self):
        b = endpoint_budget(self.cfg,.12)
        self.assertEqual(b["offset","interpolated"]["effective_ds_by_knot_m"], "60|60")
        self.assertEqual(b["route","interpolated"]["effective_ds_by_knot_m"], "12|-12")
        self.assertAlmostEqual(b["offset","first"]["predicted_sd_mm"],math.hypot(.12*math.sqrt(12),.96))
        self.assertAlmostEqual(b["offset","interpolated"]["predicted_sd_mm"],math.sqrt(.1728+.4608))

    def test_interior_knots_and_hold(self):
        self.cfg["slope_mm_per_m"] = [.12,.24,.11,-.05,.1,.6]
        self.cfg["direction_gap_mm_per_m"] = [0,.003,.015,-.02,0,.02]
        for knots in ([2],[2,5],[2,3,5]):
            self.cfg["calibration_stations"] = knots
            b = endpoint_budget(self.cfg,0)
            rows,_,_ = experiment(self.cfg,random.Random(4),0)
            for r in rows:
                self.assertAlmostEqual(b[r["layout"],r["mode"]]["predicted_mean_mm"],r["end_error_mm"],places=7)

    def test_coverage_decomposition(self):
        rows = [r for r in coverage_sweep(self.cfg) if r["layout"]=="offset" and r["gap_mm_per_m"]==.02]
        self.assertEqual([round(r["reconstructed_mm"],7) for r in rows], [10.4,5.4,2.4,2.4])
        self.assertTrue(all(abs(r["direction_bias_mm"]-2.4)<1e-10 for r in rows))

    def test_same_noise_geometry(self):
        rows = geometry_sweep(self.cfg,.12,10,640)
        raw = [r["sample_sd_mm"] for r in rows if r["mode"]=="raw"]
        self.assertEqual(len(set(raw)),1)
        zeros = [r for r in rows if r["delta_q_m"]==0]
        self.assertEqual([(r["status"],r["sample_sd_mm"]) for r in zeros], [("unidentifiable","")]*2)
