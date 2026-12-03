import copy
import subprocess
import sys
import unittest
from decimal import Decimal as D
from test_cone import ROOT, load
from cone import audit

class InfluenceTests(unittest.TestCase):
    def setUp(self):
        self.batch = load("dispersion")
        self.cal = self.batch["calibrations"][0]

    def test_extreme_two_holes(self):
        rep = audit(self.batch)
        for hole,expected in zip(rep["holes"],[("2587.5","1012.5"),("2300","900")]):
            self.assertEqual(hole["status"],"review")
            self.assertEqual(hole["dispersion"]["cv_pct"],"87.5")
            self.assertEqual(hole["dispersion"]["decision"],"exceeded")
            s = hole["influence"]
            self.assertEqual(s["max_sources"],["vessel[1]","vessel[3]"])
            trials = {r["source"]:r for r in s["trials"]}
            self.assertEqual(tuple(trials[k]["dry_kg_m3"] for k in s["max_sources"]),expected)
        self.assertEqual(rep["holes"][1]["influence"]["max_abs_delta_kg_m3"],"700")

    def test_symmetric_sources_with_recurring_dry_mass(self):
        h = self.batch["holes"][0]
        h["soil"] = {"net":"1.87"}
        h["moisture"]["wet_gross"] = 130
        expected = ["vessel[1]","vessel[3]"]
        def sources():
            inf = audit(self.batch)["holes"][0]["influence"]
            return inf["max_sources"]
        self.assertEqual(sources(),expected)
        # Convert the field masses to pounds; moisture uses its own unit.
        for record in (h["soil"],h["sand"],h["observed_hole_sand"]):
            for k,v in record.items():
                record[k] = str(D(str(v))/D(".45359237"))
        h["mass_unit"] = "lb"
        self.assertEqual(sources(),expected)
        self.cal["vessel"][2]["after"]="1.79999999999"
        self.assertEqual(sources(),["vessel[3]"])
        self.cal["vessel"][2]["after"]="1.80000000001"
        self.assertEqual(sources(),["vessel[1]"])

    def test_against_physical_row_removal(self):
        # Independently edit the input and repeat the complete legacy-mode
        # measurement chain for every published scenario.
        for setup in ("cone_only","cone_plate"):
            self.cal["vessel_setup"]=setup
            for h in self.batch["holes"]:
                h.pop("observed_hole_sand",None)
            report = audit(self.batch)
            for group in ("cone_plate","vessel","cone_only"):
                if group=="cone_only" and setup=="cone_plate":
                    continue
                for i in range(len(self.cal[group])):
                    altered = copy.deepcopy(self.batch)
                    altered["calibrations"][0][group].pop(i)
                    rerun = audit(altered,archive_version=1)
                    tag = f"{group}[{i+1}]"
                    for hole, oracle in zip(report["holes"],rerun["holes"]):
                        result = next(t for t in hole["influence"]["trials"] if t["source"]==tag)
                        self.assertLess(abs(D(result["dry_kg_m3"])-D(oracle["quantities"]["dry_kg_m3"])),D("1e-20"))

    def test_criteria(self):
        self.cal["sand_cv_limit_pct"]="87.5"
        self.assertEqual(audit(self.batch)["holes"][0]["dispersion"]["decision"],"within")
        self.cal.pop("sand_cv_limit_pct")
        hole = audit(self.batch)["holes"][0]
        self.assertEqual((hole["status"],hole["dispersion"]["decision"]),("review","no_limit"))
        self.cal["sand_cv_limit_pct"]=-2
        self.assertEqual(audit(self.batch)["holes"][0]["status"],"blocked")

    def test_shared_correction_cancels(self):
        self.cal["vessel_setup"]="cone_plate"
        self.cal["vessel"]=[{"before":5,"after":"3.1"}]*3
        hole = audit(self.batch)["holes"][0]
        for trial in hole["influence"]["trials"]:
            self.assertEqual(D(trial["delta_kg_m3"]),D(0))
        self.assertEqual(len(hole["influence"]["trials"]),6)

    def test_inadmissible_omission_keeps_baseline(self):
        # One tiny volume pour becomes smaller than the remaining cone correction.
        self.cal["cone_only"]=[{"before":5,"after":x} for x in ("4.99","4.51")]
        self.cal["vessel"]=[{"before":5,"after":x} for x in ("4.70","3.0")]
        h = audit(self.batch)["holes"][0]
        self.assertEqual(h["influence"]["state"],"partial")
        case = next(r for r in h["influence"]["trials"] if r["source"]=="cone_only[1]")
        self.assertEqual(case["error"],"nonpositive_vessel_sand")
        self.assertNotIn("dry_kg_m3",case)
        self.assertIn("dry_kg_m3",h["quantities"])

    def test_closure_of_perturbed_calibration(self):
        self.batch["holes"][0]["observed_hole_sand"]["tolerance"]=0
        h = audit(self.batch)["holes"][0]
        t = next(t for t in h["influence"]["trials"] if t["source"]=="cone_plate[1]")
        self.assertFalse(t["closure_within_tolerance"])
        self.assertIn("dry_kg_m3",t)
        self.assertEqual(h["quantities"]["closure_residual_kg"],"0")

    def test_missing_repeats_and_old_archive(self):
        for k in ("vessel","cone_only","cone_plate"):
            self.cal[k]=self.cal[k][1:2]
        hole = audit(self.batch)["holes"][0]
        self.assertEqual(hole["influence"]["state"],"no_repeats")
        public = audit(load("sddot"))
        self.assertTrue(all(h["influence"]["state"]=="reported_only" for h in public["holes"]))
        run=subprocess.run([sys.executable,str(ROOT/"cone.py"),"reopen",str(ROOT/"demo/sddot.audit.json")],capture_output=True)
        self.assertEqual(run.returncode,0,run.stderr)
