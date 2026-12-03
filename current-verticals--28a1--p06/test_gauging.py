import csv
from decimal import Decimal as D
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gauging import compute

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
BASE = (EXAMPLES / "acceptance.csv").read_bytes()

class FieldBookTests(unittest.TestCase):
    def test_widths_ends_and_areas(self):
        rows, s = compute(BASE)
        self.assertEqual([r["width_m"] for r in rows], ["1","3","4","2"])
        self.assertEqual([r["mean_m_s"] for r in rows], ["","1","0.5",""])
        self.assertEqual((s["area_m2"],s["net_discharge_m3_s"]), ("10","8"))

    def test_methods_equivalent(self):
        rows, s = compute((EXAMPLES / "paired.csv").read_bytes())
        self.assertEqual((len(rows), rows[1]["v02_m_s"], rows[1]["v08_m_s"]), (4,"0.8","1.2"))
        self.assertEqual(s["net_discharge_m3_s"], "8")

    def test_reverse_and_ties(self):
        _, s = compute((EXAMPLES / "reverse.csv").read_bytes())
        self.assertEqual((s["forward_m3_s"], s["reverse_m3_s"], s["net_discharge_m3_s"]), ("2","-6","-4"))
        self.assertEqual(s["largest_absolute_panels"][0]["line"], 3)
        _, s = compute(BASE.replace(b"0.6,0.5", b"0.6,-1.5"))
        self.assertEqual(s["net_discharge_m3_s"], "0")
        self.assertEqual(len(s["largest_absolute_panels"]), 2)

    def test_stagnation(self):
        _, s = compute(BASE.replace(b"0.6,1",b"0.6,0").replace(b"0.6,0.5",b"0.6,0"))
        self.assertEqual(s["largest_absolute_panels"], [])

    def test_reject_invalid_transcription(self):
        for a,b in [(b"V02,6",b"V02,2"),(b"V02,6",b"V02,1"),(b"V02",b"V01"),
                    (b"V01,2,2",b"V01,2,0"),(b"0,left_bank",b"1,left_bank"),
                    (b"0.6,1,,",b"0.2+0.8,,1,"),(b"0.6,1,,",b"0.6,1,2,"),
                    (b"0.6,1,,",b"0.6,NaN,,"),(b"0.6,1,,",b"0.6,1e9999,,"),
                    (b"right_bank",b"left_bank"),(b"0.6,1,,",b"pier,,,"),
                    (b"station_m",b"station_ft"),(b"0.6,1,,",b"0.6,1,,,")]:
            with self.subTest(value=b), self.assertRaises(ValueError):
                compute(BASE.replace(a,b))

    def test_publication(self):
        converted = subprocess.check_output([sys.executable, EXAMPLES / "convert_sheet.py"])
        self.assertEqual(converted,(EXAMPLES / "red_creek_si.csv").read_bytes())
        rows, s = compute(converted)
        self.assertEqual(len(rows),28)
        self.assertEqual(s["largest_absolute_panels"][0]["vertical_id"],"ft-34")
        self.assertEqual((s["start_bank"], s["channel_width_m"]), ("right_bank","21.336"))
        q = D(s["net_discharge_m3_s"]) / D(".3048")**3
        area = D(s["area_m2"]) / D(".3048")**2
        with (EXAMPLES / "red_creek_sheet.csv").open() as f:
            sheet = list(csv.DictReader(f))
        self.assertEqual(sum(D(row["sheet_flow_ft3_s"]) for row in sheet),D("73.39"))
        self.assertEqual(sum(D(row["sheet_area_ft2"]) for row in sheet),D("143.6"))
        self.assertEqual((q, area), (D("73.5356"), D("143.645")))
        self.assertLess(abs(q / D("73.39") - 1), D(".002"))

    def test_normal_entrypoint(self):
        with tempfile.TemporaryDirectory() as t:
            result = Path(t) / 'out'
            cmd = [sys.executable, str(ROOT/'gauging.py'), str(EXAMPLES/'paired.csv'), str(result),'--profile']
            for profile in ['ice','pier','wall']:
                p = subprocess.run(cmd+[profile], capture_output=True)
                self.assertEqual(p.returncode,2)
                self.assertFalse(result.exists())
            p = subprocess.run(cmd+['natural'],capture_output=True,check=True)
            self.assertIn('8 m³/s', p.stdout.decode())
            self.assertEqual(json.loads((result/'summary.json').read_text())["net_discharge_m3_s"], "8")
            before = (result/'verticals.csv').read_bytes()
            p = subprocess.run(cmd+['natural'],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual((result/'verticals.csv').read_bytes(),before)
