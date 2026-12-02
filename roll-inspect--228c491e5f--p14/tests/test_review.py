import json
import subprocess
import sys
from unittest import TestCase

import test_inspect

ROOT = test_inspect.ROOT


class ReviewTests(TestCase):
    setUp = test_inspect.Intake.setUp
    invoke = test_inspect.Intake.invoke
    packet = test_inspect.Intake.packet

    def test_csv_multiline_error_identifies_physical_lines(self):
        self.invoke()
        path = self.tmp/"bad.csv"
        path.write_text(','.join(self.fields)+'\nR,A,mark,1,,5,1,"first\nsecond\n')
        result = subprocess.run([sys.executable, str(ROOT/"roll_inspect.py"), str(self.tmp/"lot.json"),
              str(path),"--out",str(self.tmp/"bad"),"--contract",str(self.tmp/"contract.json")],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertIn("bad.csv lines 2–3",result.stderr)
        self.assertFalse((self.tmp/"bad").exists())

    def test_three_collocated_flags_share_one_group_and_keep_ids(self):
        self.rows = self.rows[:3]
        for r in self.rows:
            r.update(at="1",across="6")
        self.packet()
        html = (self.tmp/"packet"/"report.html").read_text()
        self.assertIn('G1 → A01, A02, A03',html)
        self.assertEqual(html.count('class="map-badge"'),1)

    def test_roll_and_lot_print_margins_survive_continuation(self):
        self.packet()
        doc = (self.tmp/"packet"/"report.html").read_text()
        self.assertIn("@page roll0",doc)
        self.assertIn("FIELD TRIAL 27 / REFERENCE-120",doc)
        self.assertIn("FIELD TRIAL 27 / METRIC-20",doc)
        self.assertIn("counter(page)",doc)
        self.assertIn("Recheck date",doc)

    def test_contract_change_shows_capped_and_removed_yards(self):
        baseline = self.packet()
        alt = self.contract | {"id":"candidate","hole_rule":"always_four","continuous_rule":"four_once"}
        (self.tmp/"alt.json").write_text(json.dumps(alt))
        result = subprocess.run([sys.executable,str(ROOT/"roll_inspect.py"),str(self.tmp/"lot.json"),str(self.tmp/"defects.csv"),
            "--out", str(self.tmp/"compare"),"--contract",str(self.tmp/"contract.json"),"--compare",str(self.tmp/"alt.json")],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        data = json.loads((self.tmp/"compare"/"inspection.json").read_text())
        diff = data.pop("comparison")
        self.assertEqual(data, baseline)
        self.assertEqual(diff["candidate"]["score_exact"], "104/7")
        self.assertEqual(diff["candidate"]["decision"], "ACCEPT")
        roll = diff["rolls"][1]
        self.assertEqual(roll["candidate"]["decision"],"ACCEPT")
        self.assertEqual([(v["yard"],v["selected"]["raw"],v["candidate"]["raw"],v["candidate"]["points"]) for v in roll["yards"]],[(2,6,8,4),(3,4,0,0)])
        self.assertEqual(roll["yards"][0]["candidate"]["entries"],[["B01",4],["B02",4]])

    def test_limit_only_changes_decision_without_changed_yard(self):
        self.invoke()
        alt = self.contract | {"id":"tighter lot gate", "lot_limit_per_100yd2":17}
        (self.tmp/"alt.json").write_text(json.dumps(alt))
        result = subprocess.run([sys.executable,str(ROOT/"roll_inspect.py"),str(self.tmp/"lot.json"),
            str(self.tmp/"defects.csv"),"--out", str(self.tmp/"limits"),"--contract",
            str(self.tmp/"contract.json"),"--compare",str(self.tmp/"alt.json")],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        diff=json.loads((self.tmp/"limits"/"inspection.json").read_text())["comparison"]
        self.assertEqual((diff["selected"]["decision"],diff["candidate"]["decision"]),("RECHECK","REJECT"))
        self.assertEqual(diff["selected"]["points"],diff["candidate"]["points"])
        self.assertTrue(all(not roll["yards"] for roll in diff["rolls"]))
        self.assertIn("All running-yard deductions match.",(self.tmp/"limits"/"report.html").read_text())
