import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from recognizer import distance, normalize, recognize, train

ROOT = Path(__file__).resolve().parent
EX = ROOT/"examples"


class FolioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name)/"folio.db"
        self.model = Path(self.tmp.name)/"model.json"

    def cli(self,*args,ok=True,stdin=None):
        run = subprocess.run([sys.executable,"-B",ROOT/"folio.py",*map(str,args)],input=stdin,
                             capture_output=True,text=True)
        self.assertEqual(0 if ok else 2,run.returncode,run.stderr)
        return json.loads(run.stdout) if ok else run.stderr

    def fitted(self):
        self.cli("import",self.db,EX/"training.json")
        self.cli("train",self.db,self.model)

    def test_demo_full_cli_reopen_and_feedback(self):
        result = subprocess.check_output([sys.executable,"-B",ROOT/"demo.py",self.tmp.name],text=True)
        r = json.loads(result)
        self.assertTrue(r["original_points_recovered"])
        self.assertEqual((r["imported"],r["new_training_size"]),(9,10))
        self.assertEqual(r["independent_wide_turn_before"]["decision"],"review")
        self.assertEqual(r["independent_wide_turn_after"]["label"],"turn")
        self.assertEqual(r["foldback_after"]["decision"],"review")
        self.assertEqual(r["remaining_queue"],[])
        self.assertNotEqual(r["initial_model"],r["corrected_model"])

    def test_translation_uniform_scale_and_repeated_points(self):
        raw = [[2,1],[4,7],[11,4]]
        variant = [[3*x+90,3*y-40] for x,y in raw for _ in range(3)]
        self.assertLess(distance(normalize(raw),normalize(variant)),1e-12)
        self.assertGreater(distance(normalize(raw),normalize(raw[::-1])),0.5)
        self.assertLess(distance(normalize([[0,0],[0.5,0],[9,0]]),normalize([[42,0],[100,0]])),1e-12)

    def test_invalid_stroke_and_rejected_model_leave_no_event(self):
        self.fitted()
        for raw in ("[[1,1],[1,1]]","[[1,0],[true,3]]","[[1,0],[NaN,0]]","[]"):
            self.cli("predict",self.model,"-","--log",self.db,ok=False,stdin=raw)
        m = json.loads(self.model.read_text())
        m["model"]["min_margin"] = 0.5
        self.model.write_text(json.dumps(m))
        self.assertIn("fingerprint",self.cli("predict",self.model,EX/"turn.json","--log",self.db,ok=False))
        self.assertEqual(self.cli("review",self.db,"--all"),[])

    def test_ambiguous_neighbor(self):
        rows = json.loads((EX/"training.json").read_text())
        for r in list(rows):
            if r["label"] == "turn":
                rows.append(dict(r,id=r["id"]+"-copy",label="double"))
        r = recognize(train(rows),json.loads((EX/"turn.json").read_text()))
        self.assertIn("ambiguous-neighbors",r["reasons"])
        self.assertIsNone(r["label"])

    def test_import_is_all_or_nothing_and_retry_is_idempotent(self):
        rows = json.loads((EX/"training.json").read_text())
        self.cli("import",self.db,EX/"training.json")
        broken = [dict(rows[0],id="new"),dict(rows[1],label="changed")]
        self.assertIn("rolled back",self.cli("import",self.db,"-",ok=False,stdin=json.dumps(broken)))
        self.assertEqual(self.cli("import",self.db,EX/"training.json")["unchanged"],9)
        self.assertEqual(self.cli("train",self.db,self.model)["samples"],9)

    def test_import_preserves_sampling_and_signed_event_bounds(self):
        row = {"id": "pen", "label": "line", "points": [[0, 0], [0, 0], [1, 1]]}
        self.cli("import", self.db, "-", stdin=json.dumps([row]))
        with sqlite3.connect(self.db) as db:
            saved = db.execute("SELECT points FROM samples WHERE id='pen'").fetchone()[0]
        self.assertEqual(json.loads(saved), row["points"])
        self.assertEqual(self.cli("import", self.db, "-", stdin=json.dumps([row]))["unchanged"], 1)
        row["points"].pop(0)
        self.assertIn("conflicting", self.cli("import", self.db, "-", stdin=json.dumps([row]), ok=False))
        for number in (-1, 0, 2**63):
            self.assertIn("64-bit", self.cli("inspect", self.db, number, ok=False))

    def test_concurrent_resolution_and_replay(self):
        self.fitted()
        event = self.cli("predict",self.model,EX/"wide-turn.json","--log",self.db)["event"]
        def correct(unused):
            return self.cli("resolve",self.db,event,"--label","turn")["changed"]
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(correct,range(2))),[False,True])
        self.cli("resolve",self.db,event,"--unknown",ok=False)
        self.assertEqual(self.cli("train",self.db,self.model)["samples"],10)

    def test_accepted_event_can_be_corrected(self):
        self.fitted()
        event = self.cli("predict",self.model,EX/"turn.json","--log",self.db)["event"]
        self.assertEqual(self.cli("review",self.db),[])
        self.assertEqual(self.cli("review",self.db,"--all")[0]["decision"],"accept")
        self.cli("resolve",self.db,event,"--label","dip")
        self.assertEqual(self.cli("inspect",self.db,event)["label"],"dip")

    def test_sensitive_to_training_errors_and_foreign_file(self):
        rows = json.loads((EX/"training.json").read_text())
        self.cli("import",self.db,"-",stdin=json.dumps(rows[:2]))
        self.cli("train",self.db,self.model,ok=False)
        self.assertFalse(self.model.exists())
        self.cli("import",self.db,"-",stdin=json.dumps([rows[3]]))
        self.assertIn("two examples",self.cli("train",self.db,self.model,ok=False))
        self.cli("import",self.db,EX/"training.json")
        self.model.write_text("some other file")
        self.cli("train",self.db,self.model,ok=False)
        self.assertEqual(self.model.read_text(),"some other file")
        self.cli("train",self.db,self.db,ok=False)
        self.assertEqual(self.cli("import",self.db,EX/"training.json")["unchanged"],9)


if __name__ == "__main__":
    unittest.main()
