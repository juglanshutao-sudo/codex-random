"""Independent exact witness, boundary and saved-experiment consistency checks."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from model import Shelf, cost_surface, fit, optimal, replay
from study import ROOT, read_csv, read_design, run
from witness import certificate


class Check(unittest.TestCase):
    def setUp(self):
        self.design, self.shelf = read_design(ROOT/"design.json")

    def test_certificates(self):
        self.assertEqual(certificate(), json.loads((ROOT/"evidence/witness.json").read_text()))
        for row in certificate():
            u,v = [x/100 for x in row["switch_percent"]]
            stock,cost = optimal((.49,.29,u,v),self.shelf)
            self.assertEqual(list(stock),row["optimal"])
            self.assertAlmostEqual(cost,row["cost"],places=11)
            self.assertGreater(row["runner_up_gap"],0)

    def test_one_slot(self):
        p = (.4,.3,.5,.2)
        shelf = Shelf(2,1,(1,2),(3,4))
        cost = cost_surface(p,shelf)
        # With one B, an A-first customer either substitutes or pays 3.
        self.assertAlmostEqual(cost[0,1], (.3+(.4*.5))*0 + (.4*.5)*(2+3) + .3*2)
        self.assertAlmostEqual(cost[0,0], .4*3+.3*4)
        self.assertAlmostEqual(cost[1,1], 3-.4-2*.3)

    def test_inversion(self):
        data = fit({"AB":[100,40,20], "A":[100,50,0], "B":[100,0,30]})
        self.assertAlmostEqual(data["switch"][0],.25)
        self.assertAlmostEqual(data["switch"][1],.5)
        data = fit({"AB":[100,40,20], "A":[1,1,0], "B":[1,0,0]})
        self.assertEqual(data["switch"],[0,1])
        self.assertLess(data["raw"][0],0)
        self.assertGreater(data["raw"][1],1)

    def test_insufficient_or_bad_rows(self):
        self.assertFalse(fit({"AB":[12,8,3]})["identified"])
        self.assertFalse(fit({"AB":[12,0,3],"A":[4,1,0],"B":[2,0,2]})["identified"])
        for data in [{"A":[1,0,1]},{"AB":[1,1,1]},{"-":[0,0,0]},{}]:
            with self.assertRaises(ValueError):
                fit(data)

    def test_path(self):
        # A first takes B, then B first leaves; third had no intention to buy.
        r = replay([[(0,True),(1,True),(-1,False)]],(0,1),self.shelf)
        self.assertEqual([r[k] for k in ("cost","demand","sold","first")],[4,2,1,0])
        self.assertIsNone(replay([[(-1,False)]],(0,0),self.shelf)["fill"])

    def test_reproduce(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            run(ROOT/"design.json",tmp)
            for name in ("logs.csv","replicates.csv","summary.csv","estimates.csv"):
                self.assertEqual((tmp/name).read_bytes(),(ROOT/"evidence"/name).read_bytes())
            with (tmp/"summary.csv").open() as f:
                rows = {r["regime"]:r for r in csv.DictReader(f) if r["method"]=="exposure"}
            self.assertEqual(int(rows["both_only"]["available"]),0)
            self.assertLess(float(rows["confounded"]["hi95"]),0)
            for name in ("A_to_B","B_to_A"):
                self.assertGreater(float(rows[name]["lo95"]),0)

    def test_empty_days_and_log(self):
        self.assertEqual(optimal((0,0,0,0),self.shelf),((0,0),0))
        self.assertTrue(fit(read_csv(ROOT/"examples/sales.csv"))["identified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
