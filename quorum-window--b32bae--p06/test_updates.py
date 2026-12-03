import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from quorum import compare, plan, read_report

ROOT = Path(__file__).parent.resolve()
EX = ROOT/"examples"
D = "2026-11-02T"
START = D+"16:30:00Z"


class Updates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = read_report(ROOT/"evidence/update-before.json")
        cls.after = read_report(ROOT/"evidence/update-after.json")

    def test_changed_candidate_matches_saved_cli_evidence(self):
        for policy, allowed, next_time in (("strict",False,"16:45:00"),("lenient",True,"16:30:00")):
            result = subprocess.run([sys.executable,"-B",str(ROOT/"quorum.py"),"compare",
                                     str(ROOT/"evidence/update-before.json"),str(ROOT/"evidence/update-after.json"),
                                     START,"--policy",policy],capture_output=True,check=True)
            self.assertEqual(result.stdout, (ROOT/f"evidence/update-{policy}.json").read_bytes())
            diff = json.loads(result.stdout)
            self.assertTrue(diff["available_before"])
            self.assertEqual(diff["available_after"],allowed)
            self.assertEqual(diff["next_start_at_or_after_proposal"],D+next_time+"Z")
            self.assertEqual(set(diff["source_changes"]),{"B"})
            self.assertEqual(diff["state_changes"][0]["seconds"],900)
            self.assertEqual(diff["state_changes"][0]["people"]["B"]["after"]["state"],"tentative")

    def test_exact_replacement_deadline_and_last_unbookable_second(self):
        diff = compare(self.before,self.after,D+"16:45:00Z","strict")
        self.assertTrue(diff["available_after"])
        self.assertEqual(diff["next_start_at_or_after_proposal"],D+"16:45:00Z")
        diff = compare(self.before,self.after,D+"16:45:01Z","strict")
        self.assertEqual(diff["state_changes"][0]["seconds"],1)
        self.assertIsNone(diff["next_start_at_or_after_proposal"])
        self.assertEqual(diff["blockers_after"],["B"])

    def test_roster_duration_and_no_change(self):
        unchanged = compare(self.before,self.before,START,"strict")
        self.assertEqual(unchanged["source_changes"],{})
        self.assertEqual(unchanged["state_changes"],[])
        for fault in ({"people":["A"]},{"minutes":30}):
            with self.assertRaises(ValueError):
                compare(self.before,self.after|fault,START,"strict")
        with self.assertRaisesRegex(ValueError, "超出"):
            compare(self.before,self.after,D+"17:00:01Z","strict")

    def test_lost_source_vs_reordered_fragments(self):
        with tempfile.TemporaryDirectory() as tmp:
            def from_manifest(m):
                for specs in m["people"].values():
                    for spec in specs:
                        spec["file"] = str(EX/Path(spec["file"]).name)
                path = Path(tmp)/"m.json"
                path.write_text(json.dumps(m))
                return plan(path)
            m=json.loads((EX/"update-after.json").read_text())
            m["people"]["B"] = []
            lost = compare(self.before,from_manifest(m),START,"lenient")
            self.assertIsNone(lost["next_start_at_or_after_proposal"])
            self.assertEqual(lost["state_changes"][0]["people"]["B"]["after"]["state"],"unknown")
            m=json.loads((EX/"fragments.json").read_text())
            original=from_manifest(copy.deepcopy(m))
            m["people"]["A"].reverse()
            reordered=from_manifest(m)
            result=compare(original,reordered,"2026-12-03T09:30:00Z","lenient")
            self.assertEqual((result["source_changes"],result["state_changes"]),({},[]))


if __name__=="__main__":
    unittest.main()
