"""Exercise the published CLI, including disk state after rejected score sheets."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def invoke(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "traveller.py"), *args],
                          capture_output=True, text=True)


class Tournament(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.plan = self.folder / "movement.csv"
        self.results = self.folder / "results.csv"
        self.out = self.folder / "published.json"
        self.plan.write_bytes((EX/"movement.csv").read_bytes())
        self.results.write_bytes((EX/"results.csv").read_bytes())

    def score(self):
        return invoke("score", self.plan, self.results, "--out", self.out)

    def accepted(self):
        result = self.score()
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.out.read_text())["sessions"]

    def test_recap(self):
        s, = self.accepted()
        self.assertEqual([(p["pair"], p["mp"]) for p in s["ns"]["pairs"]],
                         [("2", 4), ("1", 3.5), ("3", 1.5)])
        self.assertEqual([(p["pair"], p["mp"]) for p in s["ew"]["pairs"]],
                         [("2", 5), ("1", 3), ("3", 1)])
        self.assertEqual([r["ns_mp"] for r in s["travel"] if r["board"] == 1], [1.5, 0, 1.5])
        for row in s["travel"]:
            self.assertEqual(row["ns_mp"]+row["ew_mp"], row["top"])
        before = self.out.read_bytes()
        self.accepted()
        self.assertEqual(self.out.read_bytes(), before)

    def test_isolation(self):
        for file in (self.plan, self.results):
            content = file.read_text()
            file.write_text(content + "\n".join(content.replace("Club-A", "Club-B").splitlines()[1:])+"\n")
        sessions = self.accepted()
        self.assertEqual(len(sessions), 2)
        self.assertEqual([s["travel"][0]["top"] for s in sessions], [2, 2])

    def test_sitout_and_singleton(self):
        self.results.write_bytes((EX/"one-unplayed.csv").read_bytes())
        s, = self.accepted()
        self.assertEqual(s["ns"]["status"], "withheld")
        self.assertEqual(s["ew"]["status"], "withheld")
        np, = [r for r in s["travel"] if r["contract"] == "NP"]
        self.assertEqual((np["ns_raw"], np["ns_mp"], np["top"]), (None, None, 1))
        self.results.write_text(self.results.read_text().replace("4H,S,10", "NP,,"))
        s, = self.accepted()
        sole, = [r for r in s["travel"] if r["board"] == 1 and r["contract"] != "NP"]
        self.assertEqual((sole["ns_raw"],sole["ns_mp"],sole["top"]), (420,None,0))

    def test_all_pass(self):
        original = list(csv.reader(self.results.read_text().splitlines()))
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(original[0])
        writer.writerows(x[:4] + ["PASS", "", ""] for x in original[1:])
        self.results.write_text(out.getvalue())
        s, = self.accepted()
        for side in ("ns", "ew"):
            self.assertEqual([p["rank"] for p in s[side]["pairs"]], [1,1,1])
        self.assertTrue(all(r["ns_raw"] == 0 and r["ns_mp"] == 1 for r in s["travel"]))

    def test_refuse_bad_or_partial(self):
        self.accepted()
        before = self.out.read_bytes()
        cases = [(self.results,"4H,S,10","4H,S,14"), (self.results,",PASS,,",",PASS,W,"),
                 (self.results,"Club-A,1,1,1,4H,S,10\n",""),
                 (self.results,"4H,N,10","8H,N,10"), (self.results,"4S,S,9","4S,NE,9"),
                 (self.results,"Club-A,1,2,2","Club-A,1,1,1"),
                 (self.results,"Club-A,1,2,2","Other,1,2,2"),
                 (self.plan,"3,2,1,NONE","3,2,1,NS"),
                 (self.plan,"2,3,1,NONE,3,2","2,3,1,NONE,1,2"),
                 (self.plan,"1,2,2,NS,2,2","1,2,2,NS,1,2"),
                 (self.results,"board,contract","board,board")]
        for path, old, replacement in cases:
            with self.subTest(replacement=replacement):
                original = path.read_text()
                self.assertIn(old, original)
                path.write_text(original.replace(old, replacement))
                res = self.score()
                self.assertEqual(res.returncode, 2, res)
                self.assertEqual(res.stdout, "")
                self.assertEqual(before, self.out.read_bytes())
                path.write_text(original)

    def test_protect_inputs(self):
        alias = self.folder / "alias.json"
        alias.symlink_to(self.results)
        before = self.results.read_bytes()
        res = invoke("score", self.plan, self.results, "--out", alias)
        self.assertEqual(res.returncode, 2)
        self.assertEqual(before, self.results.read_bytes())

    def test_published_contract_examples(self):
        for vul, tricks, expected in [("NONE", 10, 590),("NS",10,790),("NS",5,-1400)]:
            result = invoke("contract","4HX","N",str(tricks),vul)
            self.assertEqual(json.loads(result.stdout)["declarer_score"], expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
