import csv
from fractions import Fraction as F
import io
from pathlib import Path
import tempfile
import unittest

import stock_sheet as stock


class PrecisionTests(unittest.TestCase):
    def test_exact_decimal_and_recurring(self):
        value = "99.99999999999999999"
        self.assertEqual(stock.exact_number(F(value)),value)
        self.assertEqual(stock.exact_number(F(-1,8)),"-0.125")
        self.assertEqual(stock.exact_number(F(1,3)),"1/3")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"formula.csv"
            path.write_text("Material,Weight (g),Dilution (%)\nM,10,"+value+"\n")
            source=stock.read_formula(path)
            template=stock.stock_template(source)
            self.assertEqual(list(csv.DictReader(io.StringIO(template)))[0]["Stock (%)"],value)
            bottle=Path(tmp)/"stock.csv";bottle.write_text(template)
            plan=stock.plan(source,stock.read_stocks(bottle,source),F(10),F(value),F("0.1"),"unknown")
            self.assertEqual(plan["status"],"ready")

    def test_feasible_ties(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.csv"
            p.write_text("Material,Weight (g),Dilution (%)\nA,.15,100\nB,.15,100\nC,.7,100\n")
            f=stock.read_formula(p)
            result=stock.plan(f,{k:(F(100),"") for k in f["net"]},F(1),F(100),F(".1"),"unknown")
            self.assertEqual([r["scale_stock_g"] for r in result["items"]],[F(".1"),F(".2"),F(".7")])
            self.assertEqual(result["ties_rounded_down"],["A"])
            self.assertEqual(result["scale_top_g"],0)
            self.assertEqual(result["status"],"approximate")
