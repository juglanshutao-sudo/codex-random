"""Checks the director's correction workflow from CSV through JSON and text."""
import json
from pathlib import Path
import tempfile
import unittest
from acceptance import EX, invoke


class Corrections(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.before = EX/"results.csv"
        self.plan = EX/"movement.csv"
        self.after = Path(tmp.name)/"revision.csv"
        self.dest = Path(tmp.name)/"published.json"

    def compare(self):
        return invoke("compare", self.plan, self.before, self.after, "--out", self.dest)

    def publication(self):
        r = self.compare()
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(self.dest.read_text())["sessions"]

    def test_single_correction(self):
        self.after.write_bytes((EX/"corrected.csv").read_bytes())
        s, = self.publication()
        b, = s["boards"]
        self.assertEqual(b["board"], 1)
        self.assertEqual([r["cause"] for r in b["rows"]], ["corrected slip","same-board comparison","same-board comparison"])
        self.assertEqual([(r["before"]["ns_mp"], r["after"]["ns_mp"]) for r in b["rows"]],
                         [(1.5,0),(0,1),(1.5,2)])
        self.assertEqual([(p["before"]["rank"],p["after"]["rank"]) for p in s["ew"]["pairs"]],
                         [(2,1),(1,2),(3,3)])
        self.assertEqual([p["boards"] for p in s["ns"]["pairs"]], [[1],[1],[1]])

    def test_order_only_and_same_score(self):
        lines = self.before.read_text().splitlines()
        self.after.write_text("\n".join([lines[0]]+list(reversed(lines[1:])))+"\n")
        self.assertEqual(self.publication(), [])
        self.after.write_text(self.before.read_text().replace("4H,S,10","4S,S,10"))
        s, = self.publication()
        b, = s["boards"]
        r, = b["rows"]
        self.assertEqual(r["before"]["ns_raw"], r["after"]["ns_raw"])
        self.assertEqual(s["ns"]["pairs"], [])

    def test_np_and_rank_only(self):
        self.after.write_bytes((EX/"one-unplayed.csv").read_bytes())
        s, = self.publication()
        self.assertEqual((s["ns"]["before"],s["ns"]["after"]), ("ranked","withheld"))
        self.assertTrue(all(r["after"]["top"]==1 for r in s["boards"][0]["rows"]))
        self.after.write_text(self.before.read_text().replace("4HX,W,8","PASS,,"))
        s, = self.publication()
        p = next(p for p in s["ns"]["pairs"] if p["pair"] == "1")
        self.assertEqual(p["causes"], ["other pairs moved in the standings"])
        self.assertEqual((p["before"]["rank"], p["after"]["rank"]), (2,1))

    def test_invalid_revision_preserves_existing_publication(self):
        self.after.write_bytes((EX/"corrected.csv").read_bytes())
        self.publication()
        saved = self.dest.read_bytes()
        self.after.write_text(self.after.read_text().replace("4H,S,9","4H,S,14"))
        result = self.compare()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.dest.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main(verbosity=2)
