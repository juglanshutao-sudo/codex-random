import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from silicon_zero import Candidate, Peak, audit, bragg, configure, read_peaks

HERE = Path(__file__).resolve().parent
EX = HERE/"examples"


class SiliconTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((EX/"640g.json").read_text())
        self.c = configure(self.raw)

    def example(self, name):
        return read_peaks(EX/name, self.c)

    def test_published_independent_bragg_table(self):
        with (EX/"nist640g_table2.csv").open() as f:
            for row in csv.DictReader(f):
                v, _ = bragg(self.c, tuple(int(row[j]) for j in "hkl"))
                self.assertLess(abs(v-float(row["calculated_2theta_deg"])), .0005)

    def test_hand_two_points(self):
        # Angles from Bragg independently give cosine factors. Two-point line has an analytic inverse.
        pair = [self.example("synthetic_wide.csv")[j] for j in (0,-1)]
        a, b = pair
        height = (a.shift-b.shift) * math.radians(1) * (-217/2)/(a.x-b.x)
        zero = a.shift + math.degrees(2*height*a.x/217)
        report, rows = audit(self.c, pair)
        self.assertAlmostEqual(report["joint"]["height_mm"], height, places=12)
        self.assertAlmostEqual(report["joint"]["zero_deg"], zero, places=12)
        self.assertIsNone(report["joint"]["reduced_chi2"])
        self.assertTrue(all(r["standardized_residual"] is None for r in rows))

    def test_wide_and_narrow(self):
        wide, _ = audit(self.c, self.example("synthetic_wide.csv"))
        narrow, _ = audit(self.c, self.example("synthetic_narrow.csv"))
        self.assertAlmostEqual(wide["joint"]["zero_deg"], .037, delta=.0006)
        self.assertAlmostEqual(wide["joint"]["height_mm"], .11, delta=.001)
        self.assertGreater(wide["zero_only"]["chi2"], wide["joint"]["chi2"]+100)
        self.assertEqual(narrow["status"], "weak-separation")
        self.assertGreater(narrow["joint"]["height_se_mm"], wide["joint"]["height_se_mm"]*10)

    def test_uncertainty_scaling_and_height_sign(self):
        peaks = self.example("synthetic_wide.csv")
        out, _ = audit(self.c, peaks)
        other, _ = audit(configure(dict(self.raw,positive_height="above-axis")),
                         [Peak(p.id,p.hkl,p.observed,p.sigma*2,p.reference,p.x) for p in peaks])
        a,b = out["joint"],other["joint"]
        self.assertAlmostEqual(a["height_mm"], -b["height_mm"])
        self.assertAlmostEqual(a["correlation_zero_height"], -b["correlation_zero_height"])
        self.assertAlmostEqual(2*a["zero_se_deg"], b["zero_se_deg"])
        self.assertAlmostEqual(a["chi2"], 4*b["chi2"])

    def test_wrong_index_leave_one(self):
        rep, rows = audit(self.c, self.example("synthetic_wrong_index.csv"))
        worst = max(rows,key=lambda r: abs(r["standardized_residual"]))
        self.assertEqual(worst["id"], "misindexed-422")
        self.assertIn(worst["id"], rep["suspect_ids"])
        self.assertAlmostEqual(worst["loo_height_mm"], .11, delta=.001)

    def test_rank_and_undefined_deletions(self):
        p,q = self.example("synthetic_wide.csv")[:2]
        rep, rows = audit(self.c, [p,p])
        self.assertEqual(rep["status"], "rank-deficient")
        self.assertIsNone(rep["joint"])
        rep, rows = audit(self.c, [p,p,q])
        self.assertEqual(rows[-1]["loo_state"], "undefined")
        self.assertAlmostEqual(rows[-1]["leverage"], 1)

    def test_held_out_and_design_forecast_without_refit(self):
        cfg = configure(json.loads((EX/"640f.json").read_text()))
        low = read_peaks(EX/"640f_low.csv",cfg)
        checks = read_peaks(EX/"640f_check.csv",cfg)
        plans = read_peaks(EX/"survey.csv",cfg,survey=True)
        base,_ = audit(cfg,low)
        result,_ = audit(cfg,low,checks,plans)
        self.assertEqual(base["joint"],result["joint"])
        estimated = {item["id"]:item for item in result["prospective_scan"]}
        # Forecast and actual inclusion with the stipulated sigma have identical covariance.
        actual,_ = audit(cfg,low + [checks[-1]])
        self.assertAlmostEqual(estimated["add-533"]["height_se_mm"],actual["joint"]["height_se_mm"],places=12)
        self.assertLess(estimated["add-533"]["height_se_mm"],estimated["repeat-111"]["height_se_mm"])
        self.assertGreater(estimated["noisy-533"]["height_se_mm"],estimated["add-400"]["height_se_mm"])
        hi = checks[-1]
        shifted = Peak(hi.id,hi.hkl,hi.observed+.6,hi.sigma,hi.reference,hi.x)
        wrong,_ = audit(cfg,low,[shifted])
        self.assertEqual(base["joint"],wrong["joint"])
        before = result["held_out"]["peaks"][-1]
        after = wrong["held_out"]["peaks"][0]
        self.assertAlmostEqual(after["discrepancy_deg"]-before["discrepancy_deg"],.6)
        self.assertGreater(after["standardized_discrepancy"],10)
        with self.assertRaisesRegex(ValueError,"distinct row ids"):
            audit(cfg,low,[low[0]])

    def test_design_rescues_leverage_and_rank(self):
        a,b,c = self.example("synthetic_wide.csv")[:3]
        repeat = Peak("repeat-a",a.hkl,a.observed,a.sigma,a.reference,a.x)
        proposal = Candidate("proposed",c.hkl,c.sigma,c.reference,c.x)
        report,_ = audit(self.c,[a,repeat,b],candidates=[proposal])
        self.assertEqual(report["loo_coverage"]["tested"],2)
        self.assertEqual(report["prospective_scan"][0]["untestable_after"],[])
        report,_ = audit(self.c,[a,repeat],checks=[b],candidates=[proposal])
        self.assertEqual(report["held_out"]["status"],"training-rank-deficient")
        self.assertIsNone(report["held_out"]["peaks"][0]["predicted_deg"])
        self.assertEqual(report["prospective_scan"][0]["untestable_after"],["proposed"])
        self.assertIsNotNone(report["prospective_scan"][0]["height_se_mm"])

    def test_temperature_and_input_limits(self):
        with self.assertRaisesRegex(ValueError,"coefficient"):
            configure(dict(self.raw,specimen_temperature_c=25))
        self.assertGreater(configure(dict(self.raw,specimen_temperature_c=25,alpha_per_c=.0000026))["lattice_at_specimen_nm"], .5431109)
        for changes in ({"radius_mm":0},{"wavelength_nm":"NaN"},{"spectrum":"unresolved"},{"geometry":"capillary"}):
            with self.assertRaises(ValueError):
                configure(dict(self.raw,**changes))
        for hkl in [(0,0,0),(2,0,0),(1,0,0),(8,8,8)]:
            with self.assertRaises(ValueError):
                bragg(self.c,hkl)

    def test_cli_measured_and_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            output = temp/"output"
            command = [sys.executable, str(HERE/"silicon_zero.py"), str(EX/"640f.json")]
            def run(peaks):
                return subprocess.run(command+[str(peaks),"--out",str(output)],capture_output=True,text=True)
            malformed = temp/"bad.csv"
            malformed.write_text("id,h,k,l,observed_2theta_deg,sigma_deg\na,1,1,1,28,nan\n")
            self.assertEqual(run(malformed).returncode,2)
            self.assertFalse(output.exists())
            self.assertEqual(run(EX/"640f_observed.csv").returncode,0)
            self.assertEqual(ET.parse(output/"residuals.svg").getroot().tag.split("}")[-1],"svg")
            self.assertEqual(json.loads((output/"report.json").read_text())["n_peaks"], 11)
            with (output/"peaks.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),11)
            self.assertEqual(run(EX/"640f_observed.csv").returncode,2)


if __name__ == "__main__":
    unittest.main()
