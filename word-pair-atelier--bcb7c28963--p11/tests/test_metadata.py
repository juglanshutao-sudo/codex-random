import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from aligner import train
from storage import load_model

ROOT = Path(__file__).resolve().parents[1]


class MetadataChecks(unittest.TestCase):
    def test_manifest_and_curve_consistency(self):
        # Duplicate examples contribute counts twice but occupy one manifest entry.
        model = train([(["s"], ["t"]), (["s"], ["t"])], 1)
        self.assertEqual((model["sentence_count"], len(model["train_pair_ids"])), (2, 1))
        edits = [
            ("train_pair_ids", ["z" * 64]), ("train_pair_ids", ["A" * 64]),
            ("train_pair_ids", model["train_pair_ids"] * 2), ("sentence_count", 0),
            ("sentence_count", True), ("iterations", 2), ("iterations", True),
            ("log_likelihood", {"forward": [0, 0], "reverse": [-1, float("inf")]}),
        ]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            path.write_text(json.dumps(model))
            self.assertEqual(load_model(path), model)
            for key, value in edits:
                with self.subTest(key=key, value=value):
                    damaged = copy.deepcopy(model)
                    damaged[key] = value
                    path.write_text(json.dumps(damaged))
                    with self.assertRaises(ValueError):
                        load_model(path)

    def test_checked_corpus_detects_a_valid_but_wrong_digest(self):
        model = json.loads((ROOT / "evidence/demo-model.json").read_text())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            path.write_text(json.dumps(model))
            cmd = [sys.executable, "-B", str(ROOT / "atelier.py"), "score", str(path),
                   str(ROOT / "data/heldout.tsv"), "--check-train", str(ROOT / "data/train.tsv")]
            expected = json.loads((ROOT / "evidence/heldout-score.json").read_text())
            self.assertEqual(json.loads(subprocess.check_output(cmd)), expected)
            model["train_pair_ids"][0] = "0" * 64
            path.write_text(json.dumps(model))
            self.assertEqual(load_model(path), model)  # plausible schema alone cannot verify authorship
            run = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("指纹集合不符", run.stderr)
            self.assertFalse(run.stdout)
