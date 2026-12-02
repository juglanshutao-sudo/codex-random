"""Boundary, coverage and end-to-end checks."""
import json
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from horizon import measure
from inference import endpoints, rounded, Z95
from oracle import population
from study import run_study


class DisparityTests(unittest.TestCase):
    def test_positive_domain_boundaries(self):
        states = [measure(v,1,1,1,0)["inverse"]["shape"] for v in
                  (-Z95, np.nextafter(-Z95,0), 0., Z95, np.nextafter(Z95,math.inf))]
        self.assertEqual(states,["empty","unbounded","unbounded","unbounded","finite"])

    def test_delta_reject_and_open_zero(self):
        self.assertEqual(measure(0,1,1,1,0)["delta"]["shape"],"withheld")
        rec = measure(.5,1,1,1,0)["delta"]
        self.assertEqual(rec["lower"],0)
        self.assertFalse(rec["lower_inclusive"])

    def test_dimensional_scaling(self):
        lo,hi = endpoints(2.,.5,80.,"inverse")
        self.assertAlmostEqual(lo,80/(2+.5*Z95))
        self.assertAlmostEqual(hi,80/(2-.5*Z95))

    def test_rounding_ties(self):
        values = rounded(np.array([-2.,2.,6.]),2,4,.5)
        np.testing.assert_array_equal(values,[0.,4.,8.])

    def test_coarse_grid_failure(self):
        self.assertEqual(population(2,0,1,4,.5,"inverse")["hit"],0.)
        self.assertGreater(population(2,0,1,4,.5,"expanded")["hit"],.99)

    def test_nominal_oracle_and_shapes(self):
        for r in (.5,2,8,20):
            for h in (0,.5,4):
                for method in ("inverse","expanded","delta"):
                    p = population(r,0,1,h,.25,method)
                    self.assertAlmostEqual(sum(p[k] for k in ("finite","unbounded","empty","withheld")),1)
                    if not h and method=="inverse":
                        self.assertAlmostEqual(p["hit"],.95)

    def test_invalid_physical_parameters(self):
        for args in [(1,0,2,1,0),(1,1,-2,-1,0),(math.nan,1,1,1,0),(1,1,1,1,-1)]:
            with self.assertRaises(ValueError):
                measure(*args)

    def test_study_end_to_end_and_nonoverwrite(self):
        with tempfile.TemporaryDirectory() as p:
            s = run_study(p,128,[2])
            self.assertEqual(s["rows"],396)
            self.assertEqual(s["primary"]["n"],128)
            self.assertEqual(json.loads((Path(p)/"summary.json").read_text()),s)
            with self.assertRaises(ValueError):
                run_study(p,128,[2])

if __name__ == "__main__":
    unittest.main()
