import copy
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

import seam

ROOT = Path(__file__).parent
EX = ROOT / "examples"


class WorksheetTests(unittest.TestCase):
    def setUp(self):
        self.plan = seam.load_plan((EX/"plan.json").read_bytes())
        self.csv = (EX/"complete.csv").read_bytes()

    def test_complete(self):
        rep = seam.inspect(self.plan,self.csv)
        self.assertFalse(rep["issues"])
        self.assertEqual([p["calculated_mm"] for p in rep["points"]],["1.2954","1.27","1.3208","",""])
        self.assertEqual([p["optical_mm"] for p in rep["points"]],["","","","1.14","1.09"])
        self.assertEqual(rep["readings"][3]["normalized"],"1.2192")

    def test_observed_zero_keeps_line_and_limit(self):
        data = (EX/"observed-zero.csv").read_bytes()
        rep = seam.inspect(self.plan,data)
        self.assertEqual([i["kind"] for i in rep["issues"]],["LIMIT"])
        point = rep["points"][3]
        self.assertEqual(point["accepted"],4)
        self.assertEqual(point["optical_mm"],"0")
        self.assertIn("line 18",point["basis"])
        self.assertEqual(rep["readings"][16]["status"],"accepted")
        self.assertIn("line 18",rep["issues"][0]["where"])

    def test_blank_and_zero_fields(self):
        for old,new,kind in ((b"45,optical_overlap,1.14",b"45,optical_overlap,","MISSING"),
                             (b"45,optical_overlap,1.14",b"45,optical_overlap,-1","INVALID"),
                             (b"45,optical_overlap,1.14,mm",b"45,optical_overlap,0,cm","INVALID"),
                             (b"60,body_hook,0.079",b"60,body_hook,0","INVALID")):
            with self.subTest(new=new):
                rep = seam.inspect(self.plan,self.csv.replace(old,new))
                self.assertEqual([i["kind"] for i in rep["issues"]],[kind])

    def test_independent_failures(self):
        plan = seam.load_plan((EX/"flags-plan.json").read_bytes())
        rep = seam.inspect(plan,(EX/"flags.csv").read_bytes())
        self.assertCountEqual([i["kind"] for i in rep["issues"]],["UNASSIGNED","MISSING","MISSING","INVALID","DUPLICATE","LIMIT","VISUAL"])
        self.assertFalse(any(p["optical_mm"] for p in rep["points"]))
        self.assertEqual(rep["points"][1]["accepted"],4)
        self.assertIn("1219.2",next(i["detail"] for i in rep["issues"] if i["kind"]=="LIMIT"))

    def test_can_minimum_mixed_units_and_ties(self):
        data = self.csv.replace(b"225,optical_overlap,1.09,mm",b"225,optical_overlap,50,mil")
        data = data.replace(b"45,optical_overlap,1.14,mm",b"45,optical_overlap,1.27,mm")
        micro,optical = seam.inspect(self.plan,data)["sample_minima"]
        self.assertEqual((micro["calculated_min_mm"],micro["optical_min_mm"]),("1.27",""))
        self.assertIn("180°",micro["minimum_sources"])
        self.assertIn("MIC-07",micro["minimum_sources"])
        self.assertEqual((optical["calculated_min_mm"],optical["optical_min_mm"]),("","1.27"))
        for text in ("45°","225°","line 18","line 22","PROJ-04"):
            self.assertIn(text,optical["minimum_sources"])

    def test_incomplete_and_zero_minima(self):
        data = (EX/"observed-zero.csv").read_bytes()
        data = data.replace(b"225,optical_overlap,1.09,mm",b"225,optical_overlap,,mm")
        optical = seam.inspect(self.plan,data)["sample_minima"][1]
        self.assertEqual((optical["optical_min_mm"],optical["overlap_count"],optical["planned_marks"]),("0",1,2))
        self.assertEqual(optical["overlap_coverage"],"partial")
        none = seam.inspect(self.plan,self.csv.splitlines(keepends=True)[0])["sample_minima"][0]
        self.assertEqual((none["overlap_coverage"],none["calculated_min_mm"]),("missing",""))
        self.assertEqual(none["complete_marks"],0)

    def test_minimum_never_combines_across_marks(self):
        data=self.csv.replace(b"180,cover_hook,0.077",b"180,cover_hook,0.080")
        data=data.replace(b"300,width,0.115",b"300,width,0.116")
        micro=seam.inspect(self.plan,data)["sample_minima"][0]
        # 60 and 300 tie at 0.051 in. Cross-mark components would give 0.049 in.
        self.assertEqual(micro["calculated_min_mm"],"1.2954")
        self.assertIn("60°",micro["minimum_sources"])
        self.assertIn("300°",micro["minimum_sources"])
        self.assertNotIn("180°",micro["minimum_sources"])

    def test_plan_geometry(self):
        for method, bad in ((0,[60,180,290]),(1,[45,45]),(1,[10])):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                p = copy.deepcopy(self.plan)
                p["samples"][method]["angles"] = bad
                seam.load_plan(json.dumps(p))

    def test_header_only(self):
        rep=seam.inspect(self.plan,self.csv.splitlines(keepends=True)[0])
        self.assertEqual(len(rep["issues"]),23)
        self.assertFalse(any(p["accepted"] for p in rep["points"]))

    def test_template(self):
        r=subprocess.run([sys.executable,"-B",str(ROOT/"seam.py"),"template",str(EX/"plan.json")],capture_output=True,check=True)
        self.assertEqual(r.stdout.count(b"\n"),24)
        self.assertIn(b"B01,45,optical_overlap,,mm,optical,",r.stdout)

    def test_export_roundtrip_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"work.zip"
            cmd = [sys.executable,"-B",str(ROOT/"seam.py"),"inspect",str(EX/"plan.json"),str(EX/"complete.csv"),"--export",str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            orig=out.read_bytes()
            with zipfile.ZipFile(io.BytesIO(orig)) as z:
                self.assertEqual(z.read("original.csv"),self.csv)
                self.assertIn(hashlib.sha256(self.csv).hexdigest().encode(),z.read("inputs.sha256"))
                report = json.loads(z.read("report.json"))
                self.assertFalse(report["issues"])
                minima = list(csv.DictReader(io.StringIO(z.read("sample_minima.csv").decode())))
                self.assertEqual(minima[1]["optical_min_mm"],report["sample_minima"][1]["optical_min_mm"])
                self.assertIn("line 22", minima[1]["minimum_sources"])
                self.assertIn("PROJ-04",minima[1]["minimum_sources"])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),orig)

    def test_negative_export_numeric_columns_and_original_text(self):
        plan = copy.deepcopy(self.plan)
        plan["end_plate"].update(value="10", unit="mil")
        data = (EX/"negative-overlap.csv").read_bytes()
        # The operator's transcription is preserved for review, even when invalid.
        data = data.replace(b"300,tightness,90", b"300,tightness,-pending")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"inspection.zip"
            pfile, cfile = Path(tmp)/"plan.json", Path(tmp)/"readings.csv"
            pfile.write_text(json.dumps(plan))
            cfile.write_bytes(data)
            run = subprocess.run([sys.executable, "-B", str(ROOT/"seam.py"), "inspect",
                                  str(pfile), str(cfile), "--export", str(dest)],capture_output=True)
            self.assertEqual(run.returncode, 1)
            with zipfile.ZipFile(dest) as bundle:
                def read_rows(name):
                    return list(csv.DictReader(io.StringIO(bundle.read(name).decode())))
                report = json.loads(bundle.read("report.json"))
                self.assertEqual(bundle.read("original.csv"), data)
                self.assertEqual(report["points"][0]["calculated_mm"], "-0.794")
                self.assertEqual(report["sample_minima"][0]["calculated_min_mm"], "-0.794")
                self.assertIn(b"calculated -0.794", bundle.read("worksheet.txt"))
                for name, field in (("points","calculated_mm"), ("sample_minima","calculated_min_mm")):
                    with self.subTest(csv=name):
                        exported = read_rows(name+".csv")[0][field]
                        self.assertEqual(Decimal(exported), Decimal(report[name][0][field]))
                readings = read_rows("readings.csv")
                self.assertEqual(readings[0]["instrument"], "'@MIC-07")
                invalid = next(r for r in readings if r["status"] == "invalid")
                self.assertEqual(invalid["value"], "'-pending")

    def test_missing_number_and_fraction(self):
        for value in (b"NaN",b"-2",b"inf",b"1e99",b"2.0x"):
            with self.subTest(value=value):
                rep=seam.inspect(self.plan,self.csv.replace(b"0.079",value,1))
                self.assertEqual(rep["issues"][0]["kind"],"INVALID")
                self.assertEqual(rep["points"][0]["calculated_mm"],"")

if __name__=="__main__":
    unittest.main()
