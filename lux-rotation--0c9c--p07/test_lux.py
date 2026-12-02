import copy
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from lux import InputError, reconcile

ROOT = Path(__file__).parent
EX = ROOT / "examples"


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)/"readings.csv"
        self.cfg = json.loads((EX/"rotation.json").read_text())
        self.rows = list(csv.reader((EX/"gallery.csv").read_text().splitlines()))

    def run_plan(self, cfg=None, rows=None):
        with self.data.open("w", newline="") as f:
            csv.writer(f).writerows(rows if rows is not None else self.rows)
        return reconcile(cfg or self.cfg, self.data)["objects"][0]

    def test_two_case_reconciliation_and_crossing(self):
        obj = self.run_plan()
        self.assertEqual(obj["historical_lxh"], [110,180])
        self.assertEqual(obj["historical_closed_lxh"], [10,10])
        self.assertEqual(obj["end_of_plan_lxh"], [190,320])
        self.assertEqual(obj["earliest_crossing"]["time"], "2026-12-01T13:00:00+01:00")
        self.assertEqual(obj["latest_crossing"]["time"], "2026-12-01T16:00:00+01:00")
        self.assertEqual([r["method"] for r in obj["ledger"]].count("long_gap"), 1)

    def test_dst_fold_and_gap_actual_elapsed(self):
        for a,b,h in [("2026-03-08T00:00-05:00","2026-03-08T04:00-04:00",3),
                      ("2026-11-01T00:00-04:00","2026-11-01T04:00-05:00",5)]:
            cfg = copy.deepcopy(self.cfg)
            cfg.update(timezone="America/New_York", as_of=b, forecast_until=b,
                       max_gap_minutes=300, open_periods=[])
            cfg["objects"] = [dict(id="test", budget_lxh=999,prior_lxh=0,
                                   placements=[dict(case="north", start=a,end=b)])]
            row = self.run_plan(cfg,[self.rows[0], ["north",a,50], ["north",b,50]])
            self.assertEqual(row["historical_lxh"],[50*h]*2)
            self.assertEqual(row["historical_closed_lxh"],[50*h]*2)

    def test_clipped_ramp_and_nonconstant_inverse(self):
        cfg = self.cfg
        cfg.update(open_periods=[],max_gap_minutes=120)
        cfg["objects"] = [dict(id="ramp",budget_lxh=20,prior_lxh=0,placements=[
            dict(case="north",start="2026-12-01T08:30+01:00",end="2026-12-01T09:30+01:00")])]
        rows = [self.rows[0],["north","2026-12-01T08:00+01:00",0],["north","2026-12-01T10:00+01:00",80]]
        obj = self.run_plan(cfg,rows)
        self.assertEqual(obj["historical_lxh"],[40,40])
        when = datetime.fromisoformat(obj["earliest_crossing"]["time"])
        frac = (when-datetime.fromisoformat("2026-12-01T08:30+01:00")).total_seconds()/3600
        self.assertAlmostEqual(20*frac + 20*frac**2, 20, places=7)

    def test_post_cutoff_never_brackets_history(self):
        cfg = self.cfg
        cfg["as_of"]="2026-12-01T09:30+01:00"
        obj = self.run_plan()
        self.assertEqual(obj["historical_lxh"],[55,90])
        self.assertEqual(obj["ledger"][1]["method"],"unbracketed")
        self.assertIsNone(obj["ledger"][1]["source_end"])

    def test_reordered_duplicate_instants(self):
        baseline = self.run_plan()
        rows = [self.rows[0]]+list(reversed(self.rows[1:]))+[["east","2026-12-01T11:00:00Z",20]]
        self.assertEqual(self.run_plan(rows=rows), baseline)
        rows[-1][-1] = 21
        with self.assertRaisesRegex(InputError,"conflicting"):
            self.run_plan(rows=rows)

    def test_overlap_negative_lux_and_naive_clock(self):
        cases = [(self.rows[1][1],-5,"finite"), ("2026-12-01T08:00",4,"offset")]
        for timestamp,lux,error in cases:
            with self.assertRaisesRegex(InputError,error):
                self.run_plan(rows=[self.rows[0],["north",timestamp,lux]])
        self.cfg["objects"][0]["placements"][1]["start"]="2026-12-01T10:59+01:00"
        with self.assertRaisesRegex(InputError,"overlapping"):
            self.run_plan()

    def test_exact_cutoff_with_six_ten_minute_intervals(self):
        cfg = self.cfg
        cfg.update(as_of="2026-10-25T01:00Z", forecast_until="2026-10-25T01:00Z", open_periods=[])
        cfg["objects"] = [dict(id="fraction",budget_lxh=1,prior_lxh=0,placements=[
            dict(case="north",start="2026-10-25T00:00Z",end=cfg["as_of"])])]
        rows = [self.rows[0]]+[["north",f"2026-10-25T00:{m:02}Z",1] for m in range(0,60,10)]
        rows.append(["north",cfg["as_of"],1])
        obj = self.run_plan(cfg,rows)
        self.assertEqual(obj["historical_lxh"],[1,1])
        self.assertEqual(obj["status_at_cutoff"],"reached")
        self.assertEqual(obj["earliest_crossing"],{"time":"2026-10-25T02:00:00+01:00","method":"interpolated"})
        self.assertEqual(obj["latest_crossing"],obj["earliest_crossing"])
        cfg["objects"][0]["budget_lxh"] = 1.0000000000000002
        obj = self.run_plan(cfg,rows)
        self.assertEqual(obj["status_at_cutoff"],"below")
        self.assertIsNone(obj["earliest_crossing"])

    def test_public_measurement_and_export(self):
        args = [sys.executable,str(ROOT/"lux.py"),str(EX/"office-plan.json"),str(EX/"office-real.csv"),"--json"]
        encoded = subprocess.check_output(args)
        output = Path(self.tmp.name)/"ledger.json"
        output.write_bytes(encoded)
        obj = json.loads(output.read_bytes())["objects"][0]
        reading = (427.75*59+427.75*61+426*60+426*60+422.5*59)/3600
        self.assertAlmostEqual(obj["historical_lxh"][0],reading)
        self.assertEqual(obj["missing_hours"],0)
        self.assertEqual(obj["earliest_crossing"],None)


if __name__ == "__main__":
    unittest.main()
