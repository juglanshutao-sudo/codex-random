from dataclasses import replace
from itertools import product
import unittest

from fin_model import Case, compute
from ledger import ROOT, read_json, scan_case
from tip_boundary import TipBoundary, boundary_witnesses


class ContinuousTip(unittest.TestCase):
    def test_registered_pairs_both_roots_with_dimensional_solver(self):
        plan = read_json(ROOT/"protocol.json")
        roots = []
        for M,bi in product(plan["mL"],plan["Bi_side"]):
            c = scan_case(plan["fixture"],M,bi,1,32)
            model = TipBoundary.from_case(c)
            roots.append(model.rho_equal_accuracy)
            a,b,d,l,m,h = boundary_witnesses(c,model)
            for row in (a,b,d,l,m,h):
                self.assertGreater(row["q_robin_W"],0)
            diff=lambda r: abs(r["err_corrected"])-abs(r["err_adiabatic"])
            self.assertGreater(diff(a),0)
            self.assertAlmostEqual(diff(b),0,places=13)
            self.assertLess(diff(d),0)
            self.assertGreater(l["err_corrected"],0)
            self.assertAlmostEqual(m["err_corrected"],0,places=13)
            self.assertLess(h["err_corrected"],0)
            self.assertLess(abs(model.rho_equal_flux-
                {0.001:0.999666800,0.01:0.996679946,0.05:0.983660055}[bi]),6e-10)
        self.assertAlmostEqual(min(roots),.44313,places=5)
        self.assertAlmostEqual(max(roots),.49828,places=5)

    def test_cold_base_grid_exterior(self):
        c = Case.parse(read_json(ROOT/"examples/cold.json"))
        model = TipBoundary.from_case(c)
        self.assertAlmostEqual(model.rho_equal_flux,.988494385,places=9)
        for rho,expected in ((0,.55125),(.5,.20620),(.9,.03127),(1.3,-.09467)):
            r,_=compute(replace(c,h_tip_W_m2K=rho*c.h_side_W_m2K),profile=False)
            self.assertLess(r["q_robin_W"],0)
            self.assertAlmostEqual(r["err_corrected"],expected,places=5)
            self.assertEqual(model.classify(rho)["corrected_bias"],
                             "magnitude_high" if abs(r["q_corrected_W"])>abs(r["q_robin_W"]) else "magnitude_low")
        self.assertEqual(model.classify(.5)["lower_absolute_error"],"corrected")

    def test_degenerate_inputs(self):
        c = Case.parse(read_json(ROOT/"examples/pin.json"))
        for case in (replace(c,h_side_W_m2K=0),replace(c,T_base_K=c.T_air_K)):
            with self.assertRaises(ValueError):
                TipBoundary.from_case(case)


if __name__ == "__main__":
    unittest.main(verbosity=2)
