import json
import math
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, localcontext
from pathlib import Path
from itertools import product
from dataclasses import replace

from fin_model import Case, compute
from ledger import ROOT, read_json, scan_case
from tip_band import belongs, evaluate_band, tolerance_band
from tip_boundary import TipBoundary


def direct_error(c, rho, method):
    changed = replace(c,h_tip_W_m2K=c.h_side_W_m2K*rho)
    row, _ = compute(changed,profile=False)
    return row["err_"+method]


def bisect_decreasing(c, method, target, hi):
    lo = 0
    for _ in range(70):
        mid = (lo+hi)/2
        if direct_error(c,mid,method)>target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


class AccuracyBands(unittest.TestCase):
    def test_all_registered_pairs_thresholds_against_dimensional_bisection(self):
        plan = read_json(ROOT/"protocol.json")
        for M,bi in product(plan["mL"],plan["Bi_side"]):
            c = scan_case(plan["fixture"],M,bi,1,16)
            model = TipBoundary.from_case(c)
            for method,z in (("adiabatic",0),("corrected",model.u)):
                band = tolerance_band(model,z,.01)
                far = 1e8
                for key,goal in (("lower",.01),("upper",-.01)):
                    if key=="lower" and direct_error(c,0,method)<=goal:
                        self.assertEqual(band[key],0)
                    elif key=="upper" and direct_error(c,far,method)>goal:
                        self.assertIsNone(band[key])
                    else:
                        expected = bisect_decreasing(c,method,goal,far)
                        self.assertAlmostEqual(band[key],expected,delta=2e-9*max(1,expected))
                for rho in (0,.25,.48,.9,.95,1,1.3,4,100):
                    self.assertEqual(belongs(band,rho),abs(direct_error(c,rho,method))<=.01)

    def test_cold_tolerance_both_sides(self):
        c = Case.parse(read_json(ROOT/"examples/cold.json"))
        report,witnesses = evaluate_band(c,.01)
        band = report["intervals"]["corrected"]
        self.assertAlmostEqual(band["lower"],.959512689045,places=11)
        self.assertAlmostEqual(band["upper"],1.018151364745,places=11)
        for w in witnesses:
            self.assertLess(w["q_robin_W"],0)
            e=abs(w["err_"+w["method"]])
            if w["position"] == "at":
                self.assertLessEqual(e,.01+3e-15)
            else:
                self.assertEqual(w["within_interval"],e<=.01)

    def test_zero_unbounded_and_invalid_tolerance(self):
        c = Case.parse(read_json(ROOT/"examples/pin.json"))
        m = TipBoundary.from_case(c)
        for z in (0,m.u):
            self.assertEqual(tolerance_band(m,z,0),dict(lower=z/m.s,upper=z/m.s))
            self.assertEqual(tolerance_band(m,z,100),dict(lower=0,upper=None))
        for invalid in (-.1,float("inf"),float("nan"),True):
            with self.assertRaises(ValueError):
                tolerance_band(m,m.u,invalid)

    def test_very_long_fin_sub_roundoff_tolerance(self):
        # At M=25 tanh(M) rounds to one; use Decimal exponentials as an independent comparator.
        plan = read_json(ROOT/"protocol.json")
        c = scan_case(plan["fixture"],25,.05,1,16)
        m = TipBoundary.from_case(c)
        self.assertEqual(math.tanh(m.M),1.0)
        band = tolerance_band(m,m.u,1e-23)
        self.assertGreater(band["upper"],band["lower"])
        with localcontext() as ctx:
            ctx.prec=75
            def dtanh(x):
                v=(2*x).exp()
                return (v-1)/(v+1)
            M,s = map(Decimal.from_float,(m.M,m.s))
            t,z = dtanh(M), dtanh(s)
            f_est = (t+z)/(1+t*z)
            for key,goal in (("lower",Decimal("1e-23")),("upper",-Decimal("1e-23"))):
                b=Decimal.from_float(band[key])*s
                f_true=(t+b)/(1+t*b)
                self.assertLess(abs(f_est/f_true-1-goal),Decimal("1e-35"))

    def test_reopen_and_reject_invalid_requests(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/"band"
            cmd=[sys.executable,"-B",str(ROOT/"ledger.py")]
            def run(*args):
                return subprocess.run([*cmd,*map(str,args)],capture_output=True,text=True)
            sample=ROOT/"examples/plate.json"
            self.assertEqual(run("band",sample,"--tolerance","-1","--out",out).returncode,2)
            self.assertFalse(out.exists())
            self.assertEqual(run("band",sample,"--out",out).returncode,0)
            self.assertEqual(run("replay",out).returncode,0)
            (out/"witnesses.csv").write_text("damaged")
            self.assertIn("witnesses.csv",run("replay",out).stderr)
            (out/"band_request.json").write_text(json.dumps({}))
            self.assertEqual(run("replay",out).returncode,2)


if __name__=="__main__":
    unittest.main(verbosity=2)
