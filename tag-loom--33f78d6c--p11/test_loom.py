import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from model import Router

ROOT = Path(__file__).resolve().parent


class DeskTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.db = self.tmp/"desk.sqlite"
        self.train = ROOT/"data/train.jsonl"
        self.inbox = ROOT/"examples/inbox.jsonl"
        self.cmd("train", self.train)

    def cmd(self, *args, fail=False, store=None):
        run = subprocess.run([sys.executable, "-B", str(ROOT/"loom.py"), str(store or self.db),
                              *map(str,args)], text=True, capture_output=True)
        if fail:
            self.assertNotEqual(run.returncode,0)
            self.assertNotIn("Traceback",run.stderr)
            return run.stderr
        self.assertEqual(run.returncode,0, run.stderr)
        if args[0] == "export":
            return [json.loads(s) for s in run.stdout.splitlines()]
        return json.loads(run.stdout)

    def write(self, name, items):
        path = self.tmp / name
        path.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in items))
        return path

    def test_intake_review_reopen_retrain(self):
        first = self.cmd("route",self.inbox)
        self.assertEqual(first,self.cmd("route",self.inbox))
        self.assertEqual(len(self.cmd("queue")),6)
        p = self.cmd("show","memo-046")["prediction"]
        self.assertIsNone(p["proposal"])
        self.assertIn("ambiguous_labels",p["reasons"])
        self.assertTrue(any(i["log_ratio"] < 0 for i in p["evidence"]))
        self.assertIsNone(self.cmd("show","memo-044")["prediction"]["proposal"])
        def decide(id, rev, *decision):
            return self.cmd("review",id,"--actor","desk","--reason","checked original", "--at",rev,*decision)
        self.assertEqual(decide("memo-047",0,"--label","disposition")["revision"],1)
        self.assertIn("stale",self.cmd("review","memo-047","--actor","desk","--reason","old","--at",0,"--exclude",fail=True))
        self.assertEqual(decide("memo-047",1,"--label","digitization")["revision"],2)
        decide("memo-044",0,"--exclude")
        rows = self.cmd("export","training")
        latest = [r for r in rows if r["id"].startswith("memo")]
        self.assertEqual([(r["id"],r["label"]) for r in latest],[("memo-047","digitization")])
        self.assertEqual(len(latest[0]["tag_loom_review"]["history"]),2)
        self.assertEqual(len(self.cmd("queue")),4)
        self.assertEqual(len(self.cmd("queue","--all")),6)
        self.assertEqual(len(self.cmd("export","audit")),6)
        trained = self.cmd("train",self.write("again.jsonl",rows),store=self.tmp/"next")
        self.assertEqual(trained["documents"],110)
        self.assertNotEqual(trained["model_id"],first["model_id"])

    def test_conflicting_batch_rolls_back(self):
        rows = [json.loads(s) for s in self.inbox.read_text().splitlines()]
        self.cmd("route",self.write("a",[rows[0]]))
        self.cmd("route",self.write("b",[rows[1],{**rows[0],"text":"entirely changed"}]),fail=True)
        self.assertEqual([r["id"] for r in self.cmd("queue")],[rows[0]["id"]])
        self.cmd("train",self.train,fail=True)
        self.assertEqual(len(self.cmd("queue")),1)

    def test_block_evaluation_leakage(self):
        first = json.loads(self.train.read_text().splitlines()[0])
        for field in ("group","id","text"):
            row = {**first,"group":"new series","id":"new id","text":"New paragraph with various terms."}
            row[field] = first[field]
            self.assertIn("overlaps training",self.cmd("evaluate",self.write("eval",[row]),fail=True))
        report = self.cmd("evaluate",ROOT/"data/holdout.jsonl")
        self.assertEqual(report["documents"],42)
        self.assertEqual(report["correct_proposals"],33)

    def test_bad_input_and_empty_evidence(self):
        db = self.tmp/"missing.sqlite"
        self.cmd("queue",store=db,fail=True)
        self.assertFalse(db.exists())
        p = self.tmp/"invalid.jsonl"
        p.write_text('{"id":"x"}\n')
        self.assertIn("required nonempty strings",self.cmd("route",p,fail=True))
        model = Router([{"id":"a","text":"书架破损","label":"repair"},
                        {"id":"b","text":"取得底片","label":"photo"}])
        self.assertEqual(model.predict("书架破损")["proposal"],"repair")
        self.assertIsNone(model.predict("123!?")["proposal"])


if __name__ == "__main__":
    unittest.main()
