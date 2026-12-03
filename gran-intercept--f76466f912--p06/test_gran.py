import csv
import io
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gran import build

ROOT = Path(__file__).resolve().parent
META = json.loads((ROOT / "examples/hansen.json").read_text())
HANSEN = (ROOT / "examples/hansen.csv").read_bytes()


def analytic(endpoint, scale=1, unit="acid_ml"):
    lines = [unit + ",pH"]
    for v in (0.9, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1):
        ph = -math.log10(0.04 * (v-endpoint) / (100+v))
        lines.append(f"{v*scale},{ph:.14f}")
    return ("\n".join(lines)+"\n").encode()


class TestGran(unittest.TestCase):
    def test_reference(self):
        r, w, p = build(META,HANSEN,3.8,None,None)
        self.assertEqual(len(p),26)
        self.assertEqual(sum(i["selected"] for i in p),8)
        self.assertEqual(r["selected"]["first_line"],20)
        self.assertAlmostEqual(r["selected"]["endpoint_ml"]*800,198.2466,3)
        self.assertEqual(len(w),15)
        self.assertLess(r["window_meq_l_range"][0],r["selected"]["meq_l"])
        # Independent published inflection endpoint put through the same unit chain.
        self.assertAlmostEqual(203/800*1000*1.6*1.01/100,4.10,2)
        self.assertAlmostEqual(203/800*50044*1.6*1.01/100,205.2,1)

    def test_known_intercept_and_units(self):
        for endpoint in (-0.25,0,0.5):
            for unit,scale in (("acid_ml",1),("acid_ul",1000),("acid_counts",800)):
                r,_,_ = build(dict(META,sample_type="whole"),analytic(endpoint,scale,unit),4.2,None,None)
                self.assertAlmostEqual(r["selected"]["endpoint_ml"],endpoint,10)
                self.assertAlmostEqual(r["selected"]["mg_l_as_caco3"],endpoint*1.616*10*50.0435,8)
                self.assertEqual(r["quantity"],"ANC")

    def test_manual_and_qc(self):
        r,_,pts = build(META,HANSEN,3.8,"23:26","Check notebook rows")
        self.assertEqual(r["selected"]["n"],4)
        self.assertEqual(r["selection"]["reason"],"Check notebook rows")
        self.assertEqual([p["source_line"] for p in pts if p["selected"]],[23,24,25,26])
        for args in [(3.8,"19:24","test"),(3.8,"23:26",None),(3.8,"27:22","test"),
                     (2.79,None,None),(5,None,None)]:
            with self.assertRaises(ValueError):
                build(META,HANSEN,*args)

    def test_invalid(self):
        for data in (b"acid_ml,pH\n0,4\n0,3\n",b"acid_ml,pH\n2,nan\n",
                     b"acid_ml,pH\n0,3\n1,3\n2,3\n3,3\n",b"acid_ml,pH\n0,15\n"):
            with self.assertRaises(ValueError):
                build(META,data,3.8,None,None)
        for key,val in [("counts_per_ml",0),("acid_eq_per_l","NaN"),("sample_ml",0),
                        ("acid_factor",False),("sample_type","missing")]:
            with self.assertRaises(ValueError):
                build(dict(META,**{key:val}),HANSEN,3.8,None,None)

    def test_point_influence(self):
        r, _, rows = build(META, HANSEN, 3.8, None, None)
        self.assertEqual(r["leave_one_out"]["strongest_source_line"], 20)
        self.assertEqual(r["leave_one_out"]["valid"], 8)
        self.assertAlmostEqual(r["leave_one_out"]["strongest_delta_ml"]*800, -0.6638, 4)
        self.assertTrue(all(p["omit_delta_ml"] == "" for p in rows if not p["selected"]))
        r, _, rows = build(META, HANSEN, 3.8, "23:26", "minimum window")
        self.assertIsNone(r["leave_one_out"]["strongest_source_line"])
        self.assertEqual(r["leave_one_out"]["valid"], 0)
        self.assertTrue(all("four" in p["omit_issue"] for p in rows if p["selected"]))
        r, _, _ = build(META, analytic(-0.25), 4.2, None, None)
        self.assertLess(abs(r["leave_one_out"]["strongest_delta_ml"]), 1e-10)

    def test_metadata_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.json"
            out = Path(tmp) / "result"
            source = (ROOT / "examples/hansen.json").read_text()
            cmd = [sys.executable, "-B", str(ROOT/"gran.py"), str(sample),
                   str(ROOT/"examples/hansen.csv"), "--out", str(out)]
            for ambiguous in (
                    source.replace('"acid_eq_per_l": 1.60', '"acid_eq_per_l": 1.60, "acid_eq_per_l": 0.160'),
                    source.replace('"sample_ml": 100', '"sample_ml": 100, "nested": {"x": 1, "x": 2}')):
                sample.write_text(ambiguous)
                failed = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(failed.returncode, 2)
                self.assertIn("duplicate sample metadata key", failed.stderr)
                self.assertFalse(out.exists())
            original = source.encode("utf-8-sig")
            sample.write_bytes(original)
            subprocess.run(cmd, check=True, capture_output=True)
            result = json.loads((out/"result.json").read_text())
            for name, payload in (("metadata", original), ("readings", HANSEN)):
                ref = result["sources"][name]
                self.assertEqual((out/ref["archive"]).read_bytes(), payload)
                self.assertEqual(ref["sha256"], hashlib.sha256(payload).hexdigest())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            cmd = [sys.executable,"-B",str(ROOT/"gran.py"),str(ROOT/"examples/hansen.json"),
                   str(ROOT/"examples/hansen.csv"),"--out",str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(len(list(csv.DictReader(io.StringIO((out/"windows.csv").read_text())))),15)


if __name__ == "__main__":
    unittest.main()
