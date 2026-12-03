"""Numerical invariants, source anchors, interval global extrema, public CLI recovery."""
import json
import math
import random
import subprocess
import sys
import unittest

from sensitivity import sensitivity_rows, regroup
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

    def test_faxen_zero_width_and_adjacent_floats(self):
        for r in (.002, .003, .006, .028, .31, .89):
            golden = 1/faxen(r)
            for k in (math.nextafter(golden, 0), golden, math.nextafter(golden, math.inf)):
                p = compare(r, k, 0, 0)
                self.assertEqual(p["faxen_box_contains_one"], k == golden)
                self.assertEqual(p["faxen_in_k_interval"], k == golden)
                self.assertEqual(p["faxen_ratio_box_lo"] <= 1 <= p["faxen_ratio_box_hi"], k == golden)
                if k == golden:
                    self.assertEqual(p["faxen_ratio"], 1)

    def test_faxen_rectangle_and_closed_endpoints(self):
        r, ur = .3, .01
        ends = [1/faxen(r-ur), 1/faxen(r+ur)]
        for k in (ends[0], ends[1], 1/faxen(r)):
            self.assertTrue(compare(r, k, 0, ur)["faxen_box_contains_one"])
        for k in (math.nextafter(ends[0], 0), math.nextafter(ends[1], math.inf)):
            self.assertFalse(compare(r, k, 0, ur)["faxen_box_contains_one"])
        k, halfwidth = 1/faxen(r), 2**-10
        for signed in (-halfwidth, halfwidth):
            p = compare(r, k+signed, halfwidth, 0)
            self.assertTrue(p["faxen_box_contains_one"])
            self.assertTrue(p["faxen_in_k_interval"])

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

    def test_exact_point_measurement_bounds(self):
        for name in ("ma_glycerol", "lab_interval"):
            doc = json.loads((ROOT/"examples"/(name+".json")).read_text())
            p = measure(doc | {"halfwidths": dict.fromkeys(FIELDS, 0)})
            for key in ("stokes_Pa_s", "faxen_Pa_s", "lambda"):
                self.assertEqual(p["input_box_bounds"][key], [p[key]]*2)

    def test_shared_scale_exact_endpoints(self):
        doc = json.loads((ROOT/"examples/shared_ruler.json").read_text())
        p = measure(doc)
        result = p["input_box_bounds"]
        independent = p["length_scale_comparison"]["independent_same_marginals"]
        self.assertEqual(result["lambda"], [p["lambda"]]*2)
        for i, scale in enumerate((.99, 1.01)):
            for key in ("stokes_Pa_s", "faxen_Pa_s"):
                self.assertEqual(result[key][i], p[key]*scale)
        self.assertAlmostEqual(independent["faxen_Pa_s"][0], 1.068126823, places=9)
        self.assertAlmostEqual(independent["faxen_Pa_s"][1], 1.1341783655, places=9)
        self.assertLess(independent["lambda"][0], p["lambda"])
        self.assertGreater(independent["lambda"][1], p["lambda"])

    def test_mixed_private_and_shared_scale(self):
        doc = sample() | {"common_length_scale_halfwidth": .015}
        p = measure(doc)
        shared = p["input_box_bounds"]
        other = p["length_scale_comparison"]["independent_same_marginals"]
        independent = measure(sample())["input_box_bounds"]
        self.assertEqual(shared["lambda"], independent["lambda"])
        rng = random.Random(310)
        ranges = [(doc[k]-doc["halfwidths"][k],doc[k]+doc["halfwidths"][k]) for k in FIELDS]
        for _ in range(500):
            e = rng.uniform(-.015, .015)
            values = [rng.uniform(*span) for span in ranges]
            for idx in (0,1,4):
                values[idx] *= 1+e
            _, stokes, corrected = estimate(values)
            for key,value in (("stokes_Pa_s",stokes),("faxen_Pa_s",corrected),("lambda",values[0]/values[1])):
                self.assertLessEqual(shared[key][0], value)
                self.assertGreaterEqual(shared[key][1], value)
                self.assertLessEqual(other[key][0], shared[key][0])
                self.assertGreaterEqual(other[key][1], shared[key][1])

    def test_scale_invalid_and_crossing_independent_contact(self):
        doc = sample() | {"d_mm": 11.9, "D_mm": 12, "halfwidths": dict.fromkeys(FIELDS,0)}
        r = measure(doc | {"common_length_scale_halfwidth": .01})
        self.assertIsNone(r["length_scale_comparison"]["independent_same_marginals"])
        self.assertLess(r["input_box_bounds"]["lambda"][1], 1)
        for fraction in (-.01, 1, float("inf"), True):
            with self.assertRaises(ValueError):
                measure(doc | {"common_length_scale_halfwidth": fraction})
        with self.assertRaises(ValueError):
            measure(doc | {"common_length_scale_halfwidth": .01, "halfwidths": None})

    def test_regroup_source_geometry_and_width_comparisons(self):
        rows = sensitivity_rows(literature())
        moved = [p["printed_lambda"] for p in rows if p["geometry_group"] != p["printed_group"]]
        self.assertEqual(moved, [.31])
        for p in rows:
            self.assertEqual(p["shared_lambda_lo"], p["geometry_lambda"])
            self.assertEqual(p["shared_lambda_hi"], p["geometry_lambda"])
            self.assertAlmostEqual(p["shared_faxen_mu_ratio_lo"], .99)
            self.assertAlmostEqual(p["shared_faxen_mu_ratio_hi"], 1.01)
            self.assertGreater(p["independent_over_shared_width"], 3.0)
        small = [x for x in regroup(rows) if x["group"]=="small"]
        self.assertEqual([x["n"] for x in small], [3,3,2])
        for x,expect in zip(small, (4.5890,4.3989,3.6319)):
            self.assertAlmostEqual(x["faxen_median_abs_error_pct"],expect,places=3)
        for x in regroup(rows):
            if x["group"]=="strong":
                self.assertEqual(x["faxen_abs_error_over_100pct"], 5)

    def test_independent_scale_ranges_against_direct_grid(self):
        def normalized_mu(d, diameter, travel):
            r = d/diameter
            return (1-2.10444*r+2.08877*r**3-.94813*r**5)*d*d/travel

        for row in sensitivity_rows(literature()):
            d, tube = row["d_mm"], row["D_mm"]
            nominal = normalized_mu(d,tube,1)
            grid = [normalized_mu(d*(.99+.02*i/1024),tube*scale,travel)/nominal
                    for i in range(1025) for scale in (.99,1.01) for travel in (.99,1.01)]
            self.assertAlmostEqual(min(grid),row["independent_faxen_mu_ratio_lo"],places=7)
            self.assertAlmostEqual(max(grid),row["independent_faxen_mu_ratio_hi"],places=7)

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
