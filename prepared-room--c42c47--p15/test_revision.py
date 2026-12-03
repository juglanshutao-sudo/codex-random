import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model import Invalid, Room
from room import load, run

ROOT = Path(__file__).parent
PENDING = ["timeout C","tell A","deliver C A ABORT","timeout A","mark BEFORE","apply A","mark AFTER"]


def scenario(events):
    return {"format":1,"title":"边界检查","tx":"T","participants":["A","B"],"events":events}


def cli(*cmd, data=None):
    return subprocess.run([sys.executable,"-B",str(ROOT/"room.py"),*cmd],text=True,input=data,capture_output=True)


class RevisionTests(unittest.TestCase):
    def test_timeout_and_append_claim_match_disks(self):
        trace = run(scenario(PENDING))
        before = trace["cuts"]["BEFORE"]["nodes"]["A"]
        self.assertEqual(([],"ABORT"),(before["log"],before["pending"]))
        self.assertEqual(["ABORT"],trace["cuts"]["AFTER"]["nodes"]["A"]["log"])
        self.assertEqual({},trace["steps"][3]["writes"])
        self.assertEqual({"A":["ABORT"]},trace["steps"][5]["writes"])

    def test_every_reported_append_matches_actual_delta(self):
        for doc in [scenario(PENDING),*[load(p) for p in (ROOT/"examples").glob("*.json")]]:
            r = Room(doc["tx"],doc["participants"])
            for event in doc["events"]:
                prev = {p:len(n.log) for p,n in r.nodes.items()}
                result = r.step(event)
                diff = {p:n.log[prev[p]:] for p,n in r.nodes.items() if len(n.log)>prev[p]}
                if "追加 " in result:
                    whom, effect = result.split(" · ", 1)
                    self.assertEqual({whom:[effect.rsplit("追加 ",1)[1]]}, diff, (event,result,diff))
                else:
                    self.assertEqual({},diff,(event,result,diff))

    def test_repeated_apply_after_recovery_has_no_writes(self):
        events = PENDING + ["crash A","restart A","tell A","deliver C A ABORT","apply A"]
        trace = run(scenario(events))
        self.assertEqual({},trace["steps"][-1]["writes"])
        self.assertIn("吸收",trace["steps"][-1]["result"])
        self.assertEqual(["ABORT"],trace["final"]["nodes"]["A"]["log"])

    def test_duplicate_mark_then_save_and_reopen(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            out = Path(tmp)/"x.json"
            s = cli("step",str(ROOT/"examples"/"partial.json"),
                    data=f"do mark Z\ndo mark Z\nn\nsave {out}\nq\n")
            self.assertTrue(out.exists(),s.stdout)
            self.assertIn("观察点重复",s.stdout)
            self.assertEqual(["mark Z","request A"],load(out)["scenario"]["events"])
            self.assertEqual(0,cli("replay",str(out)).returncode)
        with self.assertRaisesRegex(Invalid,"事件 2"):
            run(scenario(["mark Z","mark Z"]))

    def test_version_rejects_bool_and_float(self):
        for value in [True,1.0]:
            with self.subTest(value=value), self.assertRaises(Invalid):
                run({**scenario([]),"format":value})

    def test_replay_json_types_and_permuted_object_keys(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp)/"x.json"
            for value in [True,1.0,1]:
                trace=run(scenario(["request A"]))
                trace["steps"][0]["step"]=value
                path.write_text(json.dumps(trace,sort_keys=True))
                with self.subTest(value=value):
                    self.assertEqual(0 if type(value) is int else 2,cli("replay",str(path)).returncode)
