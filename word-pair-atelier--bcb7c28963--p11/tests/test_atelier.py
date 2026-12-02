import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from aligner import alignment, fit_direction, train

ROOT = Path(__file__).resolve().parents[1]


class AtelierTests(unittest.TestCase):
    def test_em_against_explicit_latent_assignments(self):
        # Independent E-step oracle enumerates all alignments, including repeated words.
        pairs = [(["x", "x"], ["a", "a", "b"]), (["y"], ["b"])]
        table, curve = fit_direction(pairs, 1)
        for word, expected_a in [("x", 2/3), ("y", 0.0), ("", 4/9)]:
            self.assertAlmostEqual(table[word].get("a", 0), expected_a)
            self.assertAlmostEqual(sum(table[word].values()), 1)
        log_prob = 0.0
        for src, tgt in pairs:
            src = ["", *src]
            sentence_prob = sum(
                math.prod(table[src[i]].get(w, 0) / len(src) for w, i in zip(tgt, assignment))
                for assignment in itertools.product(range(len(src)), repeat=len(tgt)))
            log_prob += math.log(sentence_prob)
        self.assertAlmostEqual(curve[1], log_prob)

    def test_asymmetric_coordinates_and_unknown(self):
        model = train([(["x"], ["a"]), (["z"], ["b"]), (["q"], ["c"])], 10)
        result = alignment(model, ["z", "x", "q", "z"], ["c", "a", "new"])
        self.assertEqual(result["intersection"], [(1, 1), (2, 0)])
        self.assertEqual(result["forward"][2]["status"], "oov")
        self.assertEqual(result["forward"][2]["posterior"], [])
        for row in result["forward"][:2] + result["reverse"]:
            self.assertAlmostEqual(sum(row["posterior"]), 1)

    def test_cli_workflow_and_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "reviews.sqlite"
            model = Path(temp) / "model.json"
            def run(*args, ok=True):
                p = subprocess.run([sys.executable, "-B", str(ROOT/"atelier.py"), *map(str, args)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, ok, p.stderr)
                self.assertNotIn("Traceback", p.stderr)
                return p
            run("train", ROOT/"data/train.tsv", model)
            original = model.read_bytes()
            run("train", ROOT/"data/train.tsv", model, ok=False)
            self.assertEqual(model.read_bytes(), original)
            score = json.loads(run("score", model, ROOT/"data/heldout.tsv").stdout)
            self.assertEqual(score["scores"]["intersection"]["correct"], 30)
            leak = Path(temp) / "overlap.tsv"
            leak.write_text("open the window\touvre la fenêtre\t0-0\n", encoding="utf8")
            run("score", model, leak, ok=False)
            a = [model, "open the blue window", "ouvre la fenêtre bleue"]
            run("revise", *a, "--reviews", db, "--edges", "7-0", "--note", "no", ok=False)
            self.assertFalse(db.exists())
            run("revise", *a, "--reviews", db, "--edges", "0-0 1-1 2-3 3-2", "--note", "article")
            run("revise", *a, "--reviews", db, "--edges", "", "--note", "stale", ok=False)
            reopened = json.loads(run("align", *a, "--reviews", db, "--format", "json").stdout)
            self.assertEqual(reopened["version"], 1)
            self.assertEqual(len(reopened["effective"]), 4)
            self.assertEqual(len(reopened["intersection"]), 3)
            run("revise", *a, "--reviews", db, "--base", "1", "--edges", "", "--note", "example")
            self.assertEqual(run("align", *a, "--reviews", db, "--format", "pharaoh").stdout, "\n")
            other = [model, "close the door", "ferme la porte"]
            distinct = json.loads(run("align", *other, "--reviews", db, "--format", "json").stdout)
            self.assertEqual(distinct["version"], 0)
            run("train", ROOT/"data/heldout.tsv", Path(temp)/"bad.json", ok=False)
            model.write_text('{"schema":"bad"}', encoding="utf8")
            run("align", *a, ok=False)
