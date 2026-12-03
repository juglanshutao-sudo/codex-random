import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from cone import audit

ROOT = Path(__file__).resolve().parent

def load(name):
    return json.loads((ROOT/"examples"/(name+".json")).read_text())

class ConeTests(unittest.TestCase):
    def setUp(self):
        self.data = load("calibration-day")
        self.h = self.data["holes"][0]
        self.cal = self.data["calibrations"][0]

    def hole(self):
        return audit(self.data)["holes"][0]

    def test_public_sheet(self):
        report = audit(load("sddot"))
        for hole, printed in zip(report["holes"], [("0.0825","145.2","133.5","100"),("0.0328","119.2","98.4","96")]):
            self.assertEqual(tuple(hole["dot41"][k] for k in ("volume_ft3","wet_pcf","dry_pcf","compaction_pct")), printed)
            self.assertEqual(hole["status"], "review")
            self.assertIn("reported_calibration", hole["notes"])

    def test_calibration_install_and_dispersion(self):
        rep = audit(self.data)
        cal = rep["calibrations"][0]
        self.assertEqual(cal["summary"]["cone_plate_kg"]["mean"],"0.3")
        self.assertEqual(cal["summary"]["cone_only_kg"]["mean"],"0.2")
        self.assertAlmostEqual(float(cal["summary"]["sand_kg_m3"]["mean"]),1600)
        self.assertGreater(float(cal["summary"]["sand_kg_m3"]["cv_pct"]),0)
        self.assertEqual(self.hole()["status"],"computed")
        self.assertEqual(self.hole()["quantities"]["dry_kg_m3"],"1800")

    def test_equivalent_imperial_hole(self):
        a,b = audit(self.data)["holes"][:2]
        for key in ("volume_m3","wet_kg_m3","dry_kg_m3","moisture_dry_pct","compaction_pct"):
            self.assertAlmostEqual(float(a["quantities"][key]),float(b["quantities"][key]),places=7)

    def test_per_hole_failures(self):
        for field, value, expected in [
            ("sand_lot","other","calibration_mismatch"),("sand",{"before":1,"after":1},"mass_difference"),
            ("sand",{"before":2,"after":1.8},"nonpositive_hole_sand"),
            ("conditions","oversize_correction_required","field_conditions"),
        ]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                data["holes"][0][field] = value
                holes = audit(data)["holes"]
                self.assertIn(expected,holes[0]["errors"])
                self.assertNotIn("dry_kg_m3",holes[0]["quantities"])
                self.assertEqual(holes[1]["status"],"computed")

    def test_tare(self):
        del self.h["moisture"]["tare"]
        row = self.hole()
        self.assertIn("missing_tare",row["errors"])
        self.assertIn("wet_kg_m3",row["quantities"])
        self.assertNotIn("dry_kg_m3",row["quantities"])

    def test_overlap(self):
        second = copy.deepcopy(self.cal)
        second["id"] += "-new"
        self.data["calibrations"].append(second)
        self.assertEqual(self.hole()["status"],"computed")
        del self.h["calibration_id"]
        self.assertIn("ambiguous_calibration",self.hole()["errors"])

    def test_binding_and_closure(self):
        self.h["moisture"]["hole_id"] = "different"
        self.assertIn("moisture_mismatch",self.hole()["errors"])
        self.h["observed_hole_sand"]["net"] = "99.9"
        self.assertIn("closure_mismatch",self.hole()["errors"])

    def test_duplicate_calibration(self):
        self.data["calibrations"].append(copy.deepcopy(self.cal))
        self.assertIn("ambiguous_calibration",self.hole()["errors"])

    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d)/"audit.json"
            cmd = [sys.executable,str(ROOT/"cone.py")]
            run = lambda *args: subprocess.run(cmd+list(map(str,args)),capture_output=True,text=True)
            self.assertEqual(run("audit",ROOT/"examples/calibration-day.json","-o",archive).returncode,0)
            self.assertEqual(run("reopen",archive).returncode,0)
            data = json.loads(archive.read_text())
            data["report"]["holes"][0]["quantities"]["dry_kg_m3"] = "9"
            archive.write_text(json.dumps(data))
            self.assertEqual(run("reopen",archive).returncode,2)

if __name__ == "__main__":
    unittest.main()
