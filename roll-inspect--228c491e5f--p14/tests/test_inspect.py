import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"

class Intake(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        self.lot = json.loads((EX/"lot.json").read_text())
        self.contract = json.loads((EX/"contract.json").read_text())
        with (EX/"defects.csv").open() as f:
            self.rows = list(csv.DictReader(f))
            self.fields = list(self.rows[0])

    def invoke(self):
        (self.tmp/"lot.json").write_text(json.dumps(self.lot))
        (self.tmp/"contract.json").write_text(json.dumps(self.contract))
        with (self.tmp/"defects.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, self.fields)
            writer.writeheader()
            writer.writerows(self.rows)
        return subprocess.run([sys.executable, str(ROOT/"roll_inspect.py"), str(self.tmp/"lot.json"),
            str(self.tmp/"defects.csv"), "--contract", str(self.tmp/"contract.json"), "--out", str(self.tmp/"packet")],
            capture_output=True, text=True)

    def packet(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((self.tmp/"packet"/"inspection.json").read_text())

    def test_public_roll_and_weighted_batch(self):
        data = self.packet()
        first, second = data["rolls"]
        self.assertEqual((first["points"], first["score_exact"]), (22, "44/3"))
        self.assertEqual((second["points"], second["area_yd2"], second["decision"]), (8, "25", "REJECT"))
        self.assertEqual((data["score_exact"], data["decision"]), ("120/7","RECHECK"))
        self.assertIn("B01",(self.tmp/"packet"/"report.html").read_text())

    def test_overlap_cap_and_metric_end_boundary(self):
        roll = self.packet()["rolls"][1]
        self.assertEqual([(r["yard"],r["raw"],r["points"]) for r in roll["yards"]], [(2,6,4),(3,4,4)])

    def test_exact_class_boundaries(self):
        self.rows = self.rows[:6]
        for i,(r,size) in enumerate(zip(self.rows,["3","3.01","6","6.01","9","9.01"])):
            r.update(at=str(i), size=size)
        self.assertEqual([d["raw"] for d in self.packet()["rolls"][0]["defects"]], [1,2,2,3,3,4])

    def test_contract_hole_and_roll_limit_equal(self):
        self.rows = [self.rows[-2]]
        self.contract.update(hole_rule="always_four",roll_limit_per_100yd2=16)
        roll = self.packet()["rolls"][1]
        self.assertEqual((roll["points"],roll["decision"]), (4,"ACCEPT"))

    def test_run_crossing_narrow_width(self):
        self.lot["rolls"][1]["segments"].reverse()
        self.lot["rolls"][1]["segments"][0].update(end="1.8")
        self.lot["rolls"][1]["segments"][1].update(end="18.288")
        self.rows[-1]["across"] = "110"
        self.assertIn("across", self.invoke().stderr)

    def test_point_at_inspected_end_fails(self):
        self.rows[0]["at"] = "120"
        self.assertIn("at", self.invoke().stderr)
        self.assertFalse((self.tmp/"packet").exists())

    def test_duplicate_defect_fails(self):
        self.rows.append(dict(self.rows[0]))
        self.assertIn("duplicate", self.invoke().stderr)

    def test_text_escaped(self):
        self.rows[0]["note"] = '<b>wrong</b>'
        self.packet()
        self.assertIn('&lt;b&gt;wrong&lt;/b&gt;', (self.tmp/"packet"/"report.html").read_text())
