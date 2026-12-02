import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class Sensitivity(unittest.TestCase):
    def test_presumed_zero_changes_coverage_not_recorded_amount(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t, "report")
            subprocess.run([sys.executable, str(ROOT/"flagbook.py"), str(ROOT/"examples/state-college.dly"),
                            "--out", str(out), "--presumed-zero-sensitivity"], check=True, capture_output=True)
            with (out/"monthly.csv").open() as f:
                result = {r["policy"]:r for r in csv.DictReader(f) if r["month"]=="1984-02" and r["element"]=="PRCP"}
            source, alternate = result["screened"], result["screened_without_presumed_zero"]
            self.assertEqual((source["days_used"],alternate["days_used"]),("29","21"))
            self.assertEqual(source["observed_stat"],alternate["observed_stat"])
            self.assertEqual((source["complete_month_value"],alternate["complete_month_value"]),("127.1",""))
