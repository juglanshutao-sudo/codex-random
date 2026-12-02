import json
import math
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import analyze, fit


class NumericalTests(unittest.TestCase):
    def test_independent_contrast_and_hessian(self):
        scores, cov, _, residual = fit(3, {(0, 1): 3, (1, 0): 1})
        # Scalar bisection on derivative of the one-dimensional posterior.
        lo, hi = 0.0, 2.0
        for _ in range(70):
            x = (hi + lo) / 2
            if x / 2 + 4 / (1 + math.exp(-x)) > 3:
                hi = x
            else:
                lo = x
        p = 1 / (1 + math.exp(-x))
        self.assertAlmostEqual(scores[0] - scores[1], x, places=8)
        self.assertAlmostEqual(cov[0][0] + cov[1][1] - 2 * cov[0][1],
                               2 / (1 + 8 * p * (1 - p)), places=8)
        self.assertEqual(scores[2], 0)
        self.assertEqual(cov[2][2], 1)
        self.assertLess(residual, 1e-8)

    def test_known_order_and_complete_separation(self):
        counts = {(i,j): 8 for i in range(6) for j in range(i+1,6)}
        scores, _, _, residual = fit(6, counts)
        self.assertTrue(all(a > b for a,b in zip(scores, scores[1:])))
        scores, _, _, _ = fit(2, {(0,1): 1000000})
        self.assertTrue(math.isfinite(scores[0]) and scores[0] > 0)
        self.assertLess(residual, 1e-7)

    def test_repeated_equal_evidence_tightens_contrast(self):
        def report(n):
            items = [dict(id=k,label=k) for k in "ab"]
            votes = [dict(winner="a",loser="b"),dict(winner="b",loser="a")] * n
            return analyze(items, votes)
        weak, strong = report(1), report(12)
        self.assertEqual([r["rank"] for r in weak["rankings"]], [1,1])
        self.assertGreater(weak["suggested"]["difference_sd"], strong["suggested"]["difference_sd"])

    def test_disconnect_split_and_long_cycle(self):
        items = [dict(id=k, label=k) for k in "abcde"]
        votes = [dict(winner=a,loser=b) for a,b in ["ab","ab","ba","bc","cd","da"]]
        r = analyze(items,votes)
        self.assertEqual(r["components"], [list("abcd"), ["e"]])
        self.assertEqual(r["majority_cycle"], list("abcda"))
        self.assertEqual((r["opposing"][0]["a_wins"],r["opposing"][0]["b_wins"]),(2,1))
        self.assertTrue(r["suggested"]["bridge"])
        self.assertIn("e", [r["suggested"]["a"],r["suggested"]["b"]])


class CLITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "choice #1.db"
        self.csv = ROOT / "samples" / "catalog.csv"
        self.invoke("init", self.csv, "--question", "Pick the opener")

    def invoke(self, *args, ok=True, stdin=None):
        run = subprocess.run([sys.executable, "-B", ROOT/"pairseat.py", "--db", self.db, *args],
                             capture_output=True, text=True, input=stdin)
        self.assertEqual(run.returncode == 0, ok, run.stderr)
        return run.stdout if ok else run.stderr

    def audit(self):
        return json.loads(self.invoke("export"))

    def test_reopen_undo_and_reproduce(self):
        self.assertIn("diner", self.invoke("choose", "--note", "First look", stdin="1\n"))
        before = self.audit()
        self.assertEqual(before["active_vote_ids"], [1])
        self.assertEqual(before["events"][0]["note"], "First look")
        self.invoke("vote","park","diner")
        self.invoke("undo","2","--note","mistyped")
        restored = self.audit()
        self.assertEqual(restored["analysis"], before["analysis"])
        self.assertEqual(restored["events"][-1]["target"], 2)
        self.assertEqual(restored["events"][-1]["note"], "mistyped")
        self.assertIn("within each group only", self.invoke("rank"))
        self.invoke("undo","2",ok=False)
        self.assertEqual(self.audit(),restored)

    def test_invalid_and_cancel_are_nonmutating(self):
        before = self.audit()
        self.invoke("init", self.csv, "--question", "Overwrite?", ok=False)
        self.invoke("choose",stdin="q\n")
        self.invoke("choose",stdin="")
        self.invoke("choose",stdin="3\n",ok=False)
        self.invoke("vote","park","park",ok=False)
        self.invoke("vote","fake","park",ok=False)
        self.invoke("undo",ok=False)
        self.invoke("export","--out", self.db,ok=False)
        self.assertEqual(self.audit(),before)

    def test_undo_id_range_and_recovery(self):
        self.invoke("vote", "park", "house")
        before = self.audit()
        for bad in ("0", "-1", str(2**63), "99999999999999999999999999999999"):
            message = self.invoke("undo", bad, ok=False)
            self.assertIn("vote ID must be between 1 and 9223372036854775807", message)
            self.assertNotIn("Traceback", message)
        self.assertIn("no matching active vote", self.invoke("undo", str(2**63-1), ok=False))
        self.assertEqual(before, self.audit())
        self.invoke("undo", "1")
        self.assertEqual(self.audit()["active_vote_ids"], [])

    def test_missing_session_metadata_preserves_damaged_file(self):
        with sqlite3.connect(self.db) as db:
            db.execute("DELETE FROM session")
        before = self.db.read_bytes()
        for args in (("rank",), ("export",), ("vote", "park", "house"), ("undo",)):
            message = self.invoke(*args, ok=False)
            self.assertIn("missing session record", message)
            self.assertNotIn("Traceback", message)
            self.assertEqual(self.db.read_bytes(), before)

    def test_contrast_connectivity_and_source_votes(self):
        self.invoke("vote", "diner", "park", "--note", "Opens with distance")
        self.invoke("vote", "park", "house", "--note", "Group portrait")
        before = self.audit()
        direct = json.loads(self.invoke("contrast", "park", "diner", "--json"))
        self.assertEqual([direct["a_wins"], direct["b_wins"]], [0, 1])
        self.assertEqual(direct["route"][0]["votes"][0]["note"], "Opens with distance")
        indirect = json.loads(self.invoke("contrast", "diner", "house", "--json"))
        self.assertEqual(indirect["basis"], "indirect")
        self.assertEqual([x["votes"][0]["id"] for x in indirect["route"]], [1, 2])
        self.assertIn("zero lies within", self.invoke("contrast", "diner", "house"))
        reverse = json.loads(self.invoke("contrast", "house", "diner", "--json"))
        self.assertAlmostEqual(indirect["difference"], -reverse["difference"])
        self.assertAlmostEqual(indirect["p_higher"] + reverse["p_higher"], 1.0)
        cross = json.loads(self.invoke("contrast", "house", "still", "--json"))
        self.assertEqual(cross["basis"], "disconnected")
        self.assertIsNone(cross["p_higher"])
        self.assertEqual(cross["route"], [])
        self.invoke("contrast", "diner", "diner", ok=False)
        self.invoke("contrast", "diner", "typo", ok=False)
        self.assertEqual(self.audit(), before)
        self.invoke("undo", "2")
        after = json.loads(self.invoke("contrast", "diner", "house", "--json"))
        self.assertEqual(after["basis"], "disconnected")
        self.assertEqual(after["route"], [])

    def test_contrast_uses_gap_covariance(self):
        for winner, loser in [("park", "house")] * 3 + [("house", "park")]:
            self.invoke("vote", winner, loser)
        r = json.loads(self.invoke("contrast", "park", "house", "--json"))
        self.assertAlmostEqual(r["difference"], 0.683623839, places=8)
        p = 1 / (1 + math.exp(-0.683623839))
        expected_sd = math.sqrt(2 / (1 + 8*p*(1-p)))
        self.assertAlmostEqual(r["difference_sd"], expected_sd, places=8)
        self.assertAlmostEqual(r["interval95"][0], 0.683623839 - 1.96*expected_sd, places=8)
        self.assertAlmostEqual(r["p_higher"], 0.5*math.erfc(-0.683623839 / (math.sqrt(2)*expected_sd)), places=8)

    def test_bad_input_creates_no_database(self):
        bad = self.db.parent/"bad.csv"
        self.db = self.db.parent/"bad.db"
        for content in ("id,label\na,One\n", "id,label\na,First\na,Second\n",
                        "id,label\na,One\nb,Two,Extra\n", "id,label\na,A\nb,\n"):
            bad.write_text(content, encoding="utf8")
            self.invoke("init",bad,"--question","q",ok=False)
            self.assertFalse(self.db.exists())

    def test_concurrent_writes_and_snapshot(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: self.invoke("vote","diner","park"),range(10)))
        self.assertEqual(len(self.audit()["active_vote_ids"]),10)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda _: self.invoke("undo"), range(6)))
        report = self.audit()
        self.assertEqual(len(report["active_vote_ids"]),4)
        self.assertEqual(len(report["events"]),16)
        self.assertEqual(report["analysis"]["direct"][0]["a_wins"],4)


if __name__ == "__main__":
    unittest.main()
