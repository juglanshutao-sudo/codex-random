import csv
from fractions import Fraction as F
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import stock_sheet as module

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "examples"


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.formula = module.read_formula(FOLDER / "perfumate.csv")
        self.stocks = module.read_stocks(FOLDER / "stock.csv", self.formula)

    def calculate(self, stock=None, step="0.001"):
        return module.plan(self.formula, stock or self.stocks, F(10), F("86.5"), F(step), "DPG")

    def test_template_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"stock.csv"
            path.write_text(module.stock_template(self.formula))
            stocks = module.read_stocks(path, self.formula)
            self.assertEqual(stocks["Ambroxan"][0], 10)
            self.assertEqual(self.calculate(stocks)["balance_g"], 0)

    def test_stronger_and_weaker_stock(self):
        result = self.calculate()
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["balance_g"], F(1,2))
        self.assertEqual(result["scale_net_g"], F("8.65"))
        self.assertEqual(result["original_total_g"], 10)
        weak = module.read_stocks(FOLDER/"stock-weak.csv", self.formula)
        result = self.calculate(weak)
        self.assertEqual((result["status"],result["balance_g"]), ("infeasible", -1))
        self.assertNotIn("scale_top_g",result)

    def test_output_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"weigh.csv"
            args=[sys.executable,"-B",str(ROOT/"stock_sheet.py")]
            subprocess.run(args+["--format","csv","--out",str(dest)],check=True)
            saved=dest.read_bytes()
            rows=list(csv.reader(io.StringIO(dest.read_text())))
            self.assertTrue(all(len(row)==len(rows[0]) for row in rows))
            failed=subprocess.run(args+["--step","0","--out",str(dest)],capture_output=True)
            self.assertEqual(failed.returncode,2)
            self.assertEqual(saved,dest.read_bytes())

    def test_scale_resolution(self):
        self.assertEqual(self.calculate(step="0.3")["status"],"resolution_blocked")
        for step in ["0.001","0.01","0.1"]:
            report=self.calculate(step=step)
            self.assertEqual(report["scale_net_g"]+sum(report["scale_carriers_g"].values()),10)


if __name__=="__main__":
    unittest.main()
