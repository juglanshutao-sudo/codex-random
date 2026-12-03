import csv
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "batch_id,context,fabric,form,sherds,weight_g,rim_status,rim_pct\n"


class Reports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.out = self.folder / "report"

    def command(self, csv_path, *args):
        return subprocess.run([sys.executable, str(ROOT / "rim_account.py"), str(csv_path),
                               "--out", str(self.out), *args], text=True, capture_output=True)

    def custom(self, rows, *args):
        path = self.folder / "in.csv"
        path.write_text(HEADER + rows, encoding="utf-8")
        return self.command(path, *args)

    def read(self, name):
        with (self.out / name).open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_handcheck_unknown(self):
        p = self.command(ROOT / "examples/handcheck.csv", "--by", "context")
        self.assertEqual(p.returncode, 0, p.stderr)
        a, b = self.read("groups.csv")
        self.assertEqual((a["measured_eve"], a["site_eve_pct"], a["site_weight_pct"]),
                         ("0.75", "100.0000", "66.6667"))
        self.assertEqual((b["measured_eve"], b["site_eve_pct"], b["site_weight_pct"]), ("", "", "33.3333"))
        self.assertEqual(self.read("unmeasurable.csv")[0]["batch_id"], "T3")

    def test_published_totals(self):
        p = self.command(ROOT / "examples/west_mersea.csv")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = self.read("groups.csv")
        with (ROOT / "examples/aggregate_targets.csv").open() as f:
            target = next(csv.DictReader(f))
        for field, metric in [("sherds","sherds"), ("weight_g","weight_g"), ("rim_eve","measured_eve")]:
            self.assertEqual(sum(Decimal(r[metric] or "0") for r in data), Decimal(target[field]))
        self.assertEqual(len(self.read("unrecorded.csv")), 3)
        self.assertIn("直径栏为 ?", self.read("records.csv")[3]["source"])

    def test_filter_keeps_site_denominator(self):
        p = self.command(ROOT / "examples/west_mersea.csv", "--context", "F22", "--fabric", "F48D")
        self.assertEqual(p.returncode, 0, p.stderr)
        a, = self.read("groups.csv")
        self.assertEqual((a["site_eve_pct"], a["site_weight_pct"]), ("18.1818", "2.3810"))
        self.assertEqual(self.read("records.csv")[0]["input_line"], "5")
        self.assertEqual(json.loads((self.out / "scope.json").read_text())["site"]["sherds"], 16)

    def test_sum_past_one_and_small_explicit_percentage(self):
        p = self.custom("A,C,F,J,1,1,measured,100%\nB,C,F,J,1,1,measured,0.5%\n")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.read("groups.csv")[0]["measured_eve"], "1.005")

    def test_zero_weight_and_no_measurement(self):
        p = self.custom("A,C,F1,X,2,0,unmeasurable,\nB,C,F2,Y,3,0,no_rim,\n")
        self.assertEqual(p.returncode, 0, p.stderr)
        a, b = self.read("groups.csv")
        self.assertEqual((a["measured_eve"], b["measured_eve"]), ("", "0"))
        for r in [a, b]:
            self.assertEqual((r["site_eve_pct"], r["site_weight_pct"]), ("", ""))

    def test_errors_identify_line_without_partial_output(self):
        for bad in ("measured,150%", "measured,0.25", "measured,25", "measured,0%",
                    "measured,NaN%", "unmeasurable,0%", "lost,", "measured,"):
            with self.subTest(bad=bad):
                p = self.custom("A,C,F,X,1,10," + bad + "\n")
                self.assertEqual(p.returncode, 2)
                self.assertIn("第 2 行", p.stderr)
                self.assertFalse(self.out.exists())
        p = self.custom("D,C,F,J,3,4,measured,11%\nD,C,F,J,3,4,measured,12%\n")
        self.assertIn("批次号重复", p.stderr)
        self.assertFalse(self.out.exists())

    def test_existing_output_and_empty_selection(self):
        path = ROOT / "examples/handcheck.csv"
        self.assertEqual(self.command(path,"--context","absent").returncode, 2)
        self.assertFalse(self.out.exists())
        self.out.mkdir()
        (self.out / "original").write_text("42")
        self.assertEqual(self.command(path).returncode, 2)
        self.assertEqual(list(self.out.iterdir()), [self.out / "original"])


if __name__ == "__main__":
    unittest.main()
