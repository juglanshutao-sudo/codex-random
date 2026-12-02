"""Exact-threshold, one-sided phase and independent mesh checks."""
import math
from statistics import NormalDist
import unittest
from check_phases import audit, bin_probability
from phase_envelope import bounds

class PhaseTests(unittest.TestCase):
    def test_zero_threshold_is_strict(self):
        limit=2*NormalDist().inv_cdf(.975)
        below=math.nextafter(limit,0)
        above=math.nextafter(limit,math.inf)
        for step in (below,limit):
            result=bounds(step,"inverse")
            self.assertGreater(result["coverage_infimum"],0)
            self.assertFalse(result["lower_attained"])
            self.assertGreater(bin_probability(step,.5,"inverse"),0)
        self.assertEqual(bounds(above,"inverse")["coverage_infimum"],0)
        self.assertGreater(bounds(above,"inverse")["zero_coverage_phase_fraction"],0)
        self.assertEqual(bin_probability(above,.5,"inverse"),0)

    def test_one_sided_limit(self):
        for step in (.25,1.37,2.,3.7,4.):
            for method in ("inverse","expanded"):
                result=bounds(step,method)
                p=result["lower_phase"]
                if result["lower_attained"]:
                    self.assertEqual(bin_probability(step,p,method),0)
                else:
                    lo=bin_probability(step,(p-1e-7)%1,method)
                    hi=bin_probability(step,(p+1e-7)%1,method)
                    self.assertAlmostEqual(lo,result["coverage_infimum"],places=6)
                    self.assertGreater(hi,lo)
                self.assertAlmostEqual(bin_probability(step,result["upper_phase"],method),
                                       result["coverage_maximum"])

    def test_unseen_step_mesh(self):
        for step in (.39,1.63,3.91,4.11,13.4):
            for method in ("inverse","expanded"):
                self.assertTrue(audit(step,method,64)["passed"])
            self.assertGreaterEqual(bounds(step,"expanded")["coverage_infimum"],.95-1e-15)

    def test_limit_phase_tends_to_continuous(self):
        self.assertAlmostEqual(bounds(1e-10,"inverse")["coverage_infimum"],.95,places=9)

    def test_invalid_input(self):
        for h in (math.nan,math.inf,0,-1):
            with self.assertRaises(ValueError):
                bounds(h,"inverse")
        with self.assertRaises(ValueError):
            bounds(1,"delta")
