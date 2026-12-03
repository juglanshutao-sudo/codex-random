import csv
import tempfile
import unittest
from pathlib import Path

from audit import audit
from diagnostics import diagnose, symmetric_model
from model import fit, optimal
from study import DEFAULT, ROOT, read_design


class DiagnosticsChecks(unittest.TestCase):
    def test_one_single_observation(self):
        _,shelf = read_design(DEFAULT)
        orders = []
        for sales in (0,1):
            c = {"AB":[100,49,29],"A":[100,50,0],"B":[1,0,sales]}
            f = fit(c)
            d = diagnose(c,f)["A_to_B"]
            self.assertEqual(d["single_slots"],1)
            self.assertEqual(d["simultaneous_bound"],[0,1])
            self.assertTrue(d["clipped"])
            orders.append(optimal((f["p_A"],f["p_B"],*f["switch"]),shelf)[0])
        self.assertEqual(orders,[(5,3),(0,8)])

    def test_support_regimes(self):
        c = {"AB":[100000,49000,29000],"A":[100000,50500,0],"B":[100000,0,75500]}
        d = diagnose(c,fit(c))["A_to_B"]
        self.assertTrue(d["simultaneous_bound"][0]<.949<d["simultaneous_bound"][1])
        self.assertFalse(d["warnings"])
        self.assertTrue(diagnose({"AB":c["AB"]},fit({"AB":c["AB"]}))["A_to_B"]["warnings"])
        # Incompatible even after allowing simultaneous sampling error.
        c["B"] = [100000,0,0]
        self.assertIsNone(diagnose(c,fit(c))["A_to_B"]["simultaneous_bound"])

    def test_symmetric_inverse(self):
        c = {"AB":[100,40,20],"A":[100,50,0],"B":[100,0,40]}
        p = symmetric_model(c,fit(c))
        self.assertAlmostEqual(p[2],.5)
        self.assertEqual(p[2],p[3])

    def test_audit_rebuild(self):
        with tempfile.TemporaryDirectory() as target:
            audit(DEFAULT,Path(target))
            for name in ("baselines.csv","paired.csv","support.csv"):
                self.assertEqual((Path(target)/name).read_bytes(),(ROOT/"evidence/v2"/name).read_bytes())
        with (ROOT/"evidence/v2/support.csv").open() as f:
            rows = [r for r in csv.DictReader(f) if r["regime"]=="rare_B_only" and r["direction"]=="A_to_B"]
        self.assertEqual(sum(r["clipped"]=="True" for r in rows),22)
        self.assertEqual(sum(int(r["single"])==0 for r in rows),8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
