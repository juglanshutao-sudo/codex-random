import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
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

    def test_independent_failures(self):
        plan = seam.load_plan((EX/"flags-plan.json").read_bytes())
        rep = seam.inspect(plan,(EX/"flags.csv").read_bytes())
        self.assertCountEqual([i["kind"] for i in rep["issues"]],["UNASSIGNED","MISSING","MISSING","INVALID","DUPLICATE","LIMIT","VISUAL"])
        self.assertFalse(any(p["optical_mm"] for p in rep["points"]))
        self.assertEqual(rep["points"][1]["accepted"],4)
        self.assertIn("1219.2",next(i["detail"] for i in rep["issues"] if i["kind"]=="LIMIT"))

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
                self.assertFalse(json.loads(z.read("report.json"))["issues"])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),orig)

    def test_missing_number_and_fraction(self):
        for value in (b"NaN",b"-2",b"inf",b"1e99",b"",b"2.0x"):
            with self.subTest(value=value):
                rep=seam.inspect(self.plan,self.csv.replace(b"0.079",value,1))
                self.assertEqual(rep["issues"][0]["kind"],"INVALID")
                self.assertEqual(rep["points"][0]["calculated_mm"],"")

if __name__=="__main__":
    unittest.main()
