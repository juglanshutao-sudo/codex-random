from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import unittest

from oracle import accepts
from prediction import predict
from tableau import parse

HERE = Path(__file__).resolve().parent
TRAIN = (HERE / "examples/prediction-training.tsv").read_text()
QUERY = (HERE / "examples/unseen.tsv").read_text()


def run(*args):
    return subprocess.run([sys.executable, "-B", str(HERE / "strata.py"), *args],
                          cwd=HERE, text=True, capture_output=True)


class PredictionTests(unittest.TestCase):
    def test_strict_json_replay_at_any_depth(self):
        for part, field in [("root", "format"), ("nested", "status")]:
            result = run("replay", f"evidence/revision/duplicate-{part}.json")
            self.assertEqual(result.returncode, 2)
            self.assertIn(f"duplicate JSON key '{field}'", result.stderr)
        self.assertEqual(run("replay", "evidence/session/lesson.json").returncode, 0)

    def test_unseen_profiles_reordered_columns_and_orders_outside_v1_layers(self):
        result = run("predict", "examples/prediction-training.tsv", "examples/unseen.tsv", "--json", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.loads(result.stdout)
        choices = doc["inputs"]["/choice/"]
        self.assertEqual([r["candidate"] for r in choices if r["possible"]], ["[x]", "[y]"])
        self.assertEqual(choices[0]["witness_order"], ["A", "C", "B"])
        self.assertEqual(doc["oracle"]["unique_winner_orders"]["/choice/"], {"[x]":1,"[y]":3,"[z]":0})
        self.assertEqual(sum(r["possible"] for r in doc["inputs"]["/tie/"]), 0)
        self.assertEqual(doc["oracle"]["tied_orders"]["/tie/"], 4)
        self.assertEqual(doc["oracle"]["unique_winner_orders"]["/only/"], {"[u]":4})

    def test_ties_coexist_with_one_possible_strict_winner(self):
        query = "input\tcandidate\tA\tB\tC\nq\tx\t0\t1\t0\nq\ty\t0\t1\t0\nq\tz\t1\t0\t0"
        report = predict(parse(TRAIN), parse(query, labelled=False), True)
        self.assertEqual([r["possible"] for r in report["inputs"]["q"]], [False,False,True])
        self.assertEqual(report["oracle"]["tied_orders"]["q"], 2)

    def test_empty_query_and_mismatched_constraint_rejected(self):
        with self.assertRaisesRegex(ValueError, "no candidates"):
            parse("input\tcandidate\tA\tB\tC\n\n", labelled=False)
        for query in (QUERY.replace("C\tA\tB", "C\tA\tD"), QUERY.replace("C\tA\tB", "C\tA\tA"),
                      QUERY.replace("C\tA\tB", "winner\tA\tB")):
            with self.assertRaises(ValueError):
                predict(parse(TRAIN), parse(query, labelled=False))

    def test_training_conflict_has_distinct_status(self):
        report = predict(parse((HERE / "examples/cycle.tsv").read_text()), parse(QUERY, labelled=False), True)
        self.assertEqual(report["status"], "training-conflict")
        self.assertEqual(report["inputs"], {})
        self.assertTrue(all(p["source"] == "training" for p in report["training_core"]))
        self.assertEqual(report["oracle"]["admissible_orders"], 0)

    def test_impossible_core_resolves_with_each_member_removed(self):
        train = parse("input\tcandidate\twinner\tA\tB\nq\tx\t1\t0\t1\nq\ty\t0\t1\t0")
        query = parse("input\tcandidate\tA\tB\nq\tx\t1\t0\nq\ty\t0\t1", labelled=False)
        core = predict(train, query, True)["inputs"]["q"][0]["blocking_core"]
        self.assertEqual({r["source"] for r in core}, {"training", "query"})
        profiles = {"training": {c.line:c.counts for c in train.groups["q"]},
                    "query": {c.line:c.counts for c in query.groups["q"]}}
        pairs = [(profiles[r["source"]][r["winner_line"]], profiles[r["source"]][r["rival_line"]]) for r in core]
        orders = list(permutations(range(2)))
        self.assertFalse(any(accepts(order, pairs) for order in orders))
        for i in range(len(core)):
            self.assertTrue(any(accepts(order, pairs[:i]+pairs[i+1:]) for order in orders))

    def test_wide_tables_use_demotion_without_factorial_search(self):
        cols = list("ABCDEFGHI")
        train = parse("\t".join(["input","candidate","winner", *cols]) + "\n" +
                      "\t".join(["g","w","1", *(["0"]*9)]))
        query = parse("\t".join(["input","candidate", *cols]) + "\n" +
                      "\t".join(["q","x", *(["0"]*9)]), labelled=False)
        self.assertEqual(predict(train, query)["inputs"]["q"][0]["witness_order"], cols)
        with self.assertRaisesRegex(ValueError, "7 constraints"):
            predict(train, query, True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
