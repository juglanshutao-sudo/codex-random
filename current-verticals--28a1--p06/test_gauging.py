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

class ReviewRegressionTests(unittest.TestCase):
    def test_unterminated_quote_line_span(self):
        with self.assertRaisesRegex(ValueError, "第 4 至 5 行：CSV"):
            compute(BASE.replace(b"V02,6", b'"V02,6'))
        with self.assertRaisesRegex(ValueError, "第 1 至 5 行：CSV"):
            compute(b'"' + BASE)

    def test_cross_line_record(self):
        with self.assertRaisesRegex(ValueError, "第 3 至 4 行"):
            compute(BASE.replace(b"V01,2",b'"V\n01",2'))

    def test_peak_external_and_cancellation(self):
        _, s = compute((EXAMPLES / "red_creek_si.csv").read_bytes())
        share = D(s["largest_absolute_panels"][0]["gross_share_pct"])
        self.assertEqual(share, D("6.5042"))
        self.assertEqual(share.quantize(D(".1")), D("6.5"))
        _, s = compute((EXAMPLES / "reverse.csv").read_bytes())
        self.assertEqual(s["gross_panel_discharge_m3_s"], "8")
        self.assertEqual(s["largest_absolute_panels"][0]["gross_share_pct"], "75")
        _, s = compute(BASE.replace(b"0.6,0.5", b"0.6,-1.5"))
        self.assertEqual(s["net_discharge_m3_s"], "0")
        self.assertEqual([p['gross_share_pct'] for p in s['largest_absolute_panels']], ['50','50'])
        cancel = BASE.replace(b"0.6,1,,", b"0.2+0.8,,-2,2").replace(b"0.6,0.5",b"0.6,0")
        rows, s = compute(cancel)
        self.assertEqual(rows[1]['mean_m_s'], '0')
        self.assertEqual(s["gross_panel_discharge_m3_s"], '0')
        self.assertEqual(s["largest_absolute_panels"], [])

    def test_concurrent_empty_dest_and_missing_parents(self):
        from unittest.mock import patch
        from gauging import publish, rename_new

        rows, s = compute(BASE)
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "new" / "archive" / "result"
            inode = []
            def rival_then_rename(stage, output):
                subprocess.run([sys.executable, "-c",
                                "from pathlib import Path; import sys; Path(sys.argv[1]).mkdir()",
                                str(output)], check=True)
                inode.append(output.stat().st_ino)
                rename_new(stage, output)
            with patch("gauging.rename_new", side_effect=rival_then_rename):
                with self.assertRaises((ValueError, FileExistsError)):
                    publish(dest, rows, s)
            self.assertEqual(dest.stat().st_ino, inode[0])
            self.assertEqual(list(dest.iterdir()), [])
            self.assertEqual(list(dest.parent.iterdir()), [dest])
            publish(Path(temp) / "another" / "dir" / "book", rows, s)
            self.assertTrue((Path(temp) / "another/dir/book/summary.json").is_file())

class ReconciliationTests(unittest.TestCase):
    def test_real_sheet_residuals(self):
        from reconcile import compare
        book = (EXAMPLES / "red_creek_si.csv").read_bytes()
        ref = (EXAMPLES / "red_creek_reference.csv").read_bytes()
        head, rows, status = compare(book, ref)
        records = {r[0]: dict(zip(head,r)) for r in rows}
        self.assertEqual(records["ft-34"]["delta_ft3_s"], "0.0429")
        self.assertEqual(records["ft-40"]["delta_ft3_s"], "0.0494")
        self.assertEqual(sum(D(r[-1]) for r in rows), D(".1456"))
        self.assertIn("最大分区绝对差 0.049400 ft³/s，回查 ft-40", status)

    def test_id_join_with_reordered_si_reference(self):
        from reconcile import compare
        reference = b"vertical_id,area_m2,discharge_m3_s\nR,0,0\nV02,4,2\nL,0,0\nV01,6,6\n"
        _, rows, status = compare(BASE,reference)
        self.assertEqual([r[2] for r in rows],[4,5,3,2])
        self.assertIn("全部一致", status)
        for bad in [reference.replace(b"V02",b"V01"), reference.replace(b"V02",b"other"),
                    reference.replace(b"area_m2",b"area_ha"), reference.replace(b"V01,6,6",b"V01,-1,6")]:
            with self.assertRaises(ValueError):
                compare(BASE,bad)
