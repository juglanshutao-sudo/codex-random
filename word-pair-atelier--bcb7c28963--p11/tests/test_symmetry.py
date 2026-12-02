import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from aligner import read_pairs, symmetrize

ROOT = Path(__file__).resolve().parents[1]


class SymmetryChecks(unittest.TestCase):
    def test_growth_chain_missing_seed_and_covered_endpoints(self):
        f = {(2, 2), (1, 1), (0, 0), (6, 3)}
        r = {(2, 2), (1, 2), (7, 5)}
        chosen, stages = symmetrize(f, r, "grow-diag-final")
        self.assertEqual(set(stages["grow-diag"]), {(0, 0), (1, 1)})
        self.assertEqual(stages["final-forward"], [(6, 3)])
        self.assertEqual(stages["final-reverse"], [(7, 5)])
        self.assertNotIn((1, 2), chosen)
        self.assertEqual(symmetrize(f, r, "union")[0], sorted(f | r))
        self.assertEqual(symmetrize({(0, 1)}, {(1, 0)}, "grow-diag-final")[0], [(0, 1), (1, 0)])

    def test_optional_suggestions_keep_human_edges(self):
        src, tgt, gold = read_pairs(ROOT / "data/coordination-probes.tsv", gold=True)[0]
        a = [str(ROOT / "evidence/demo-model.json"), " ".join(src), " ".join(tgt)]
        def run(*args):
            return subprocess.check_output([sys.executable, "-B", str(ROOT / "atelier.py"), *args], text=True)
        base = json.loads(run("align", *a, "--format", "json"))
        grow = json.loads(run("align", *a, "--sym", "grow-diag-final", "--format", "json"))
        self.assertEqual(base["effective"], base["intersection"])
        self.assertNotEqual(grow["effective"], base["effective"])
        self.assertEqual(grow["additions"]["final-reverse"], [[2, 8]])
        self.assertNotIn((2, 8), gold)
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "revisions.sqlite")
            gold_text = " ".join(f"{i}-{j}" for i, j in sorted(gold))
            run("revise", *a, "--reviews", db, "--edges", gold_text, "--note", "两处 blue")
            for method in ["intersection", "grow-diag-final", "union"]:
                self.assertEqual(run("align", *a, "--reviews", db, "--sym", method,
                                     "--format", "pharaoh").strip(), gold_text)
            run("revise", *a, "--reviews", db, "--base", "1", "--edges", "", "--note", "清空")
            self.assertEqual(run("align", *a, "--reviews", db, "--sym", "grow-diag-final",
                                 "--format", "pharaoh"), "\n")
