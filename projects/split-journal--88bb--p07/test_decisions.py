import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from test_journal import ROOT, audit, block, cli, transaction


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "examples/payday.qif").read_text()
        template = cli(["-", "--format", "decisions"], self.raw)
        self.assertEqual(template.returncode, 0, template.stderr)
        self.template = json.loads(template.stdout)
        self.assertEqual(self.template["input_sha256"], hashlib.sha256(self.raw.encode()).hexdigest())
        self.pair = {"legs":["T35.1","T60.1"], "reason":"Bank receipt RP-28 identifies payment B."}
        self.template["pairs"] = [self.pair]

    def review(self, *args, raw=None):
        with tempfile.TemporaryDirectory() as stage:
            decision_path = Path(stage, "review.json")
            decision_path.write_text(json.dumps(self.template))
            return cli(["-", "--format", "json", "--decisions", str(decision_path), *args],
                       self.raw if raw is None else raw)

    def test_replay_and_remaining_candidates(self):
        p = self.review()
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["summary"]["matched_pairs"], 2)
        self.assertEqual(r["summary"]["unmatched_legs"], 2)
        self.assertEqual(r["summary"]["ambiguous_legs"], 0)
        manual = next(p for p in r["pairs"] if p["method"] == "manual")
        self.assertEqual(manual["reason"], self.pair["reason"])
        self.assertEqual(set(manual["legs"]),set(self.pair["legs"]))

    def test_source_and_policy_binding(self):
        for args, data, clue in [((), self.raw + "\n", "digest"),
                                 (("--days", "4"), self.raw, "policy")]:
            p = self.review(*args, raw=data)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, "")
            self.assertIn(clue, p.stderr)

    def test_rejects_invalid_decisions(self):
        for pairs, clue in [([self.pair, self.pair], "reuse"),
                            ([dict(self.pair, legs=["T35.1", "T7.3"])], "eligible"),
                            ([dict(self.pair, reason=" ")], "reason"),
                            ([dict(self.pair, legs=["T35.1","T990.1"])], "unknown")]:
            self.template["pairs"] = pairs
            p = self.review()
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn(clue, p.stderr)
            self.assertEqual(p.stdout, "")

    def test_window_after_manual_choice(self):
        self.raw = (block("A", transaction("-1", "[B]") * 2) +
                    block("B", transaction("1", "[A]") * 2))
        self.template["input_sha256"] = hashlib.sha256(self.raw.encode()).hexdigest()
        legs = audit(self.raw)["transfers"]
        self.template["pairs"] = [dict(self.pair, legs=[legs[0]["id"],legs[2]["id"]])]
        p = self.review()
        self.assertEqual(p.returncode, 0, p.stderr)
        pairs = json.loads(p.stdout)["pairs"]
        self.assertEqual({p["method"] for p in pairs}, {"manual","reciprocal"})
        self.assertEqual(len(pairs),2)


if __name__ == "__main__":
    unittest.main()
