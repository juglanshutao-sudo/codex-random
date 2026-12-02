"""Numerical invariants, source anchors, interval global extrema, public CLI recovery."""
import json
import random
import subprocess
import sys
import unittest

from falling_ball import ROOT, FIELDS, box, compare, estimate, faxen, haberman_sayre, literature, measure

def sample():
    return json.loads((ROOT/"examples/lab_interval.json").read_text())


class Physics(unittest.TestCase):
    def test_unconfined_limit(self):
        self.assertEqual(faxen(0), 1)
        self.assertEqual(haberman_sayre(0), 1)
        self.assertAlmostEqual(faxen(1e-10), 1, places=8)

    def test_published_anchors_and_reversals(self):
        rows = literature()
        self.assertEqual(len(rows), 12)
        lookup = {row["lambda"]: row for row in rows}
        for ratio, pct in ((.1,4.5890),(.2,-2.5892),(.31,-21.1155),(.89,815.9414)):
            self.assertAlmostEqual(lookup[ratio]["faxen_error_pct"], pct, places=3)
        self.assertGreater(lookup[.41]["k"],lookup[.52]["k"])
        self.assertGreater(lookup[.89]["k"],lookup[.90]["k"])
        self.assertEqual(sum(p["faxen_in_k_interval"] for p in rows),3)

    def test_direction_of_reciprocal_intervals(self):
        p = compare(.89,130.6154,7.556402,.018303858)
        self.assertAlmostEqual(p["speed_observed_lo"],1/138.171802)
        self.assertLess(p["speed_observed_lo"], p["speed_observed_hi"])
        self.assertGreater(p["faxen_ratio_box_lo"],8)
        self.assertFalse(p["faxen_box_contains_one"])

    def test_ma_absolute_units_and_reference(self):
        doc=json.loads((ROOT/"examples/ma_glycerol.json").read_text())
        p=measure(doc)
        self.assertAlmostEqual(p["speed_m_s"],.104/790)
        self.assertAlmostEqual(p["stokes_Pa_s"],14.01657,places=5)
        self.assertAlmostEqual(p["faxen_Pa_s"],1.60887,places=5)
        self.assertAlmostEqual(p["faxen_vs_calibration_error_pct"],45.8497,places=3)
        self.assertIsNone(p["input_box_bounds"])

    def test_diameter_derivatives_against_difference(self):
        for key, result_key in (("d_mm","dln_mu_dln_d"),("D_mm","dln_mu_dln_D")):
            s=sample()
            center=measure(s)
            eps=1e-5
            s[key]*=1+eps
            up=measure(s)["faxen_Pa_s"]
            s[key]*=(1-eps)/(1+eps)
            down=measure(s)["faxen_Pa_s"]
            derivative=(up-down)/(2*eps*center["faxen_Pa_s"])
            self.assertAlmostEqual(derivative,center[result_key],places=7)

    def test_interior_extremum_and_exhaustive_scan(self):
        # Span all three stationary points of d²F(d/D) at fixed tube size.
        center=(6.45,10,1900,1000,20,100)
        widths=(2.95,0,0,0,0,0)
        bounds=box(center,widths)["faxen_Pa_s"]
        ds=[3.5+i*5.9/5000 for i in range(5001)]
        estimates=[estimate((d,*center[1:]))[2] for d in ds]
        self.assertGreater(bounds[1],max(estimates[0],estimates[-1]))
        self.assertAlmostEqual(bounds[0],min(estimates),places=4)
        self.assertAlmostEqual(bounds[1],max(estimates),places=4)

    def test_box_encloses_shared_input_and_exact_limits(self):
        s=sample()
        center=[s[k] for k in FIELDS]
        widths=[s["halfwidths"][k] for k in FIELDS]
        bounds=box(center,widths)
        rng=random.Random(131)
        for _ in range(500):
            values=[v+rng.uniform(-w,w) for v,w in zip(center,widths)]
            _,a,b=estimate(values)
            for val,key in [(a,"stokes_Pa_s"),(b,"faxen_Pa_s")]:
                self.assertTrue(bounds[key][0] <= val <= bounds[key][1])
        degenerate=box(center,[0]*6)["faxen_Pa_s"]
        self.assertAlmostEqual(degenerate[0],estimate(center)[2])
        self.assertAlmostEqual(degenerate[1],estimate(center)[2])

    def test_input_rejections_and_near_contact(self):
        for edit in ({"d_mm":12},{"rho_s_kg_m3":1200},{"t_s":0},
                     {"temperature_C":-280},{"eccentricity_mm":6},{"halfwidths":{}},
                     {"L_mm":float("nan")},{"timing":"steady?"}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                measure(sample()|edit)
        near=sample()|{"d_mm":11.99,"halfwidths":None}
        self.assertIsNone(measure(near)["D_perturb_mu_change_pct"]["minus_1pct"])
        s=sample()
        s["halfwidths"]["d_mm"]=20
        with self.assertRaises(ValueError):
            measure(s)
        with self.assertRaises(ValueError):
            compare(.91,10,1,.1)

    def test_command_error_and_recovery(self):
        def call(*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"run.py"),*args],capture_output=True,text=True)
        failed=call("row",".88")
        self.assertEqual(failed.returncode,2)
        self.assertIn("输入错误",failed.stderr)
        self.assertEqual(call("row",".88","--k","100").returncode,2)
        self.assertEqual(call("measure","missing_input_file.json").returncode,2)
        for args in (("row",".89"),("row",".88","--k","100","--uk","3","--ur",".01"),
                     ("measure",str(ROOT/"examples/lab_interval.json"))):
            ok=call(*args)
            self.assertEqual(ok.returncode,0,ok.stderr)
            self.assertIn("lambda",json.loads(ok.stdout))


if __name__ == "__main__":
    unittest.main(verbosity=2)
