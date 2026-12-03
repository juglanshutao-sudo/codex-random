import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from column import report, soundings

def run(path, bottom, top, breaks, gap=100):
    with Path("data",path).open() as f:
        header, rows = next(soundings(f))
    return report(header,rows,bottom,top,gap,breaks)

class DiagnosisTests(unittest.TestCase):
    def test_complete_bands_vs_frozen_v1(self):
        d=run("AQM00091765_2026010100.txt",1000,500,[700,850])
        frozen=json.loads(Path("evidence/real.json").read_text())
        self.assertEqual(d["intervals"],frozen["intervals"])
        self.assertEqual(d["records"],frozen["records"])
        self.assertAlmostEqual(sum(b["supported_pw_mm"] for b in d["bands"]),frozen["column_pw_mm"])
        self.assertAlmostEqual(sum(b["share_of_supported_pw"] for b in d["bands"]),1)
        self.assertEqual([b["missing_hpa"] for b in d["bands"]],[0,0,0])

    def test_actual_interrupted_observation(self):
        filename="AQM00091765_2026050500.txt"
        self.assertEqual(hashlib.sha256(Path("data",filename).read_bytes()).hexdigest(),
                         "264fb35dec68ea18f163bd559aadea8730f8b86c095dfd0ee3cacb989f3f48a8")
        d=run(filename,1000,500,[850,700])
        self.assertEqual(d["column_pw_mm"],None)
        self.assertEqual([r["kind"] for r in d["support_runs"]],["integrated","gap","integrated"])
        gap=d["support_runs"][1]
        self.assertEqual((gap["bottom_hpa"],gap["top_hpa"]),(639.43,622.95))
        self.assertEqual(gap["record_issues"],{"43":["temperature_missing","depression_missing"]})
        self.assertAlmostEqual(d["bands"][-1]["missing_hpa"],16.48)
        self.assertAlmostEqual(d["supported_pw_mm"],64.9180481064)
        self.assertAlmostEqual(sum(b["supported_pw_mm"] for b in d["bands"]),d["supported_pw_mm"])

    def test_arbitrary_break_inside_gap_and_supported_slab(self):
        d=run("missing-middle.txt",990,910,[980,953,948,940])
        for b in d["bands"]:
            self.assertAlmostEqual(b["covered_hpa"]+b["missing_hpa"],b["bottom_hpa"]-b["top_hpa"])
            if b["covered_hpa"] == 0:
                self.assertIsNone(b["mean_mixing_ratio_g_kg"])
                self.assertIsNone(b["share_of_supported_pw"])
            else:
                self.assertAlmostEqual(b["mean_mixing_ratio_g_kg"]*b["covered_hpa"]/98.0665,
                                       b["supported_pw_mm"])
        self.assertAlmostEqual(sum(b["supported_pw_mm"] or 0 for b in d["bands"]),d["supported_pw_mm"])
        self.assertEqual(d["bands"][2]["status"],"uncovered")

    def test_invalid_breaks_and_fully_unsupported_runs(self):
        for bad in [[900,900],[850],[1000],[math.nan]]:
            with self.assertRaises(ValueError): run("metpy-example.txt",1000,850,bad)
        d=run("metpy-example.txt",1000,900,[960],gap=1)
        self.assertEqual(len(d["support_runs"]),1)
        self.assertEqual(d["support_runs"][0]["pw_mm"],None)
        self.assertTrue(all(b["supported_pw_mm"] is None for b in d["bands"]))

    def test_diagnosis_cli(self):
        args=[sys.executable,"column.py","integrate","data/AQM00091765_2026050500.txt",
              "--station","AQM00091765","--utc","2026-05-05T00","--bottom","1000","--top","500",
              "--break-at","850","700","--format","diagnosis"]
        result=subprocess.run(args,capture_output=True,check=True)
        self.assertIn(b"line 43: temperature_missing, depression_missing",result.stdout)
        self.assertIn(b"complete column: n/a",result.stdout)
