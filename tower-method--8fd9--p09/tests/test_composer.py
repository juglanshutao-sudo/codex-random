import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tower import compose

BASE = Path(__file__).resolve().parents[1]


def score(name="plain"):
    return json.loads((BASE / "examples" / (name + ".json")).read_text())


class Composition(unittest.TestCase):
    def test_sbs(self):
        trace, proof = compose(score("classroom"))
        self.assertEqual(proof["status"], "true-closed")
        self.assertEqual([trace[i].row for i in (12,24,36)], ["132564","132645","123456"])
        self.assertEqual(proof["distinct_rows"], 36)

    def test_internal_rounds(self):
        doc = score()
        doc["touch"][0]["repeat"] = 10
        _, proof = compose(doc)
        self.assertTrue(proof["closed"])
        self.assertEqual(proof["status"], "false")
        self.assertEqual(proof["duplicate_occurrences"], 60)
        self.assertEqual(proof["first_repeat"], {"row":"123456","first":0,"again":60})

    def test_collision_away_from_rounds(self):
        doc = score()
        doc["methods"]["PB"]["pn"] = "x16.16"
        doc["touch"][0]["repeat"] = 1
        _, proof = compose(doc)
        self.assertFalse(proof["closed"])
        self.assertEqual(proof["first_repeat"], {"row":"214365","first":1,"again":3})

    def test_open_splice(self):
        doc = score()
        doc["methods"]["Second"] = {"pn":"14"}
        doc["touch"] = [{"method":"PB"},{"method":"Second"}]
        trace, proof = compose(doc)
        self.assertEqual(proof["status"], "unique-open")
        self.assertEqual(trace[-1].row, "153246")
        self.assertEqual(trace[-1].method, "Second")

    def test_input_rejections(self):
        for patch in ({"stage": True},{"bpm": 0},{"touch":[]},{"touch":[{"method":"bad"}]},
                      {"touch":[{"method":"PB","call":"nope"}]},
                      {"touch":[{"method":"PB","repeat":50000}]},{"stages":6}):
            doc = score()
            doc.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                compose(doc)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            inp = BASE / "examples/classroom.json"
            dest = Path(td)/"export"
            cmd = [sys.executable,str(BASE/"tower.py"),"render",str(inp),str(dest)]
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            sample = BASE / "examples/classroom"
            for name in ("proof.json","rows.tsv","touch.mid"):
                self.assertEqual((dest/name).read_bytes(), (sample/name).read_bytes())
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)

    def test_cli_bad_json_and_open_exit(self):
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td)/"input.json"
            cmd = [sys.executable, str(BASE/"tower.py"), "prove", str(inp)]
            inp.write_text('{"stage": 6, "stage": 4}')
            p = subprocess.run(cmd, capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertIn("重复".encode(),p.stderr)
            doc = score()
            doc["touch"][0]["repeat"]=1
            inp.write_text(json.dumps(doc))
            p = subprocess.run(cmd, capture_output=True)
            self.assertEqual(p.returncode,1)
            self.assertEqual(json.loads(p.stdout)["status"],"unique-open")
