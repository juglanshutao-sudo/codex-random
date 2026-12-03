"""Exercise separate symbolic/concrete evidence and reuse of authenticated saved trees."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check import verify
from engine import analyze, requery
from model import Invalid, read_json, with_targets


class RequeryTests(unittest.TestCase):
    def setUp(self):
        self.net = read_json(ROOT / "examples/send.json")
        self.more = read_json(ROOT / "examples/send-new-targets.json")

    def test_distinct_evidence_budgets(self):
        for budget, status in ((0, "unknown"), (1, "unknown"), (2, "covered")):
            result = analyze(self.net, 1, budget)
            self.assertEqual([q["status"] for q in result["queries"]], [status, "unknown"])
            self.assertIsNone(result["queries"][0]["node"])
            self.assertEqual(verify(self.net, result)["traces_replayed"], int(budget == 2))
        result = analyze(self.net, 2, 0)
        self.assertTrue(result["complete"])
        self.assertEqual([q["status"] for q in result["queries"]], ["covered", "uncoverable"])

    def test_cached_partial_query_without_fresh_search(self):
        saved = analyze(self.net, 1, 2)
        with patch("engine.tree", side_effect=AssertionError("rebuilt tree")):
            result = requery(self.net, saved, self.more, 0)
        self.assertEqual(result["nodes"], saved["nodes"])
        self.assertEqual([q["status"] for q in result["queries"]],
                         ["covered", "covered", "covered", "unknown", "unknown", "covered"])
        self.assertEqual(result["queries"][0]["witness"], {"trace": [], "final": [1, 0]})
        self.assertEqual(result["queries"][2]["witness"], {"trace": ["send"], "final": [0, 1]})
        self.assertEqual(verify(with_targets(self.net, self.more), result)["open_edges"], 1)

    def test_complete_tree_queries_and_prior_certificate(self):
        net = read_json(ROOT / "examples/pipeline.json")
        old = read_json(ROOT / "evidence/pipeline.certificate.json")
        targets = [[0, 0], [5, 2], [7, 7], [10**30, 5]]
        result = requery(net, old, targets, 12)
        self.assertEqual(result["nodes"], old["nodes"])
        self.assertEqual(result["model_sha256"], analyze(with_targets(net, targets), 500, 0)["model_sha256"])
        self.assertTrue(verify(with_targets(net, targets), result)["complete"])
        self.assertTrue(all(q["status"] == "covered" for q in result["queries"]))
        saved = analyze(self.net, 2, 2)
        self.assertEqual(requery(self.net, saved, [[1, 1]], 0)["queries"][0]["status"], "uncoverable")
        self.assertEqual(requery(self.net, saved, [], 0)["queries"], [])

    def test_tampered_source_and_reissued_claims_rejected(self):
        source = analyze(self.net, 1, 2)
        for label in ("stale digest", "invented edge", "bad witness", "missing witness", "false negative"):
            bad = copy.deepcopy(source)
            if label == "stale digest":
                bad["model_sha256"] = "f" * 64
            elif label == "invented edge":
                bad["nodes"][0]["missing"] = []
            elif label == "bad witness":
                bad["queries"][0]["witness"]["trace"] = ["send", "send"]
            elif label == "missing witness":
                bad["queries"][0]["witness"] = None
            else:
                bad["queries"][1]["status"] = "uncoverable"
            with self.subTest(label=label), self.assertRaises(Invalid):
                requery(self.net, bad, self.more, 0)
        for targets in ([[True, 0]], [[1, 0, 1]], None):
            with self.assertRaises(Invalid):
                requery(self.net, source, targets, 0)

    def test_files_can_travel_between_processes(self):
        def run(program, *args):
            return subprocess.run([sys.executable, "-B", str(ROOT / program), *map(str, args)],
                                  cwd=ROOT, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            src = ROOT / "examples/send.json"
            targets = ROOT / "examples/send-new-targets.json"
            old, new = Path(tmp) / "old.json", Path(tmp) / "new.json"
            self.assertEqual(run("omega.py", src, "--nodes", 1, "--export", old).returncode, 0)
            cmd = (src, "--reuse", old, "--targets", targets, "--witness-states", 0)
            self.assertEqual(run("omega.py", *cmd, "--export", new).returncode, 0)
            self.assertEqual(run("check.py", src, new).returncode, 2)
            receipt = run("check.py", src, new, "--targets", targets)
            self.assertTrue(json.loads(receipt.stdout)["verified"])
            self.assertEqual(run("omega.py", *cmd, "--nodes", 1).returncode, 2)
            before = old.read_bytes()
            self.assertEqual(run("omega.py", *cmd, "--export", old).returncode, 2)
            self.assertEqual(old.read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
