import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from engine import train
from tagger import load_model

ROOT = Path(__file__).resolve().parents[1]


class ModelImport(unittest.TestCase):
    def test_rejects_corrupt_models_at_cli_preserving_existing_output(self):
        original = train([(["fly", "now"], ["VERB", "ADV"])])
        corruptions = [
            ("weights", []), ("weights", {"bias": []}),
            ("weights", {"bias": {"NOUN": 1}}),
            ("weights", {"bias": {"VERB": True}}),
            ("weights", {"bias": {"VERB": float("nan")}}),
            ("weights", {"bias": {"VERB": 1e308}}),
            ("lexicon", {"fly": {"VERB": -1}}),
            ("lexicon", {"fly": {"PUNCT": 1}}),
            ("labels", ["VERB", {}]), ("labels", ["VERB", "VERB"]),
            ("fallback", "X"), ("train_fingerprints", ["broken"]),
            ("training.mistakes", [False]), ("training.epochs", 0),
            ("training.tokens", 999), ("training.sources", "not a list")
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            model, text, out = [root/file for file in ("bad.json", "input.txt", "old.tsv")]
            text.write_text("we fly")
            out.write_text("saved worksheet")
            for key, bad in corruptions:
                with self.subTest(key=key, bad=bad):
                    obj = copy.deepcopy(original)
                    container = obj["training"] if "." in key else obj
                    container[key.split(".")[-1]] = bad
                    model.write_text(json.dumps(obj))
                    result = subprocess.run([sys.executable, str(ROOT/"tagger.py"), "tag", model, text, "-o", out],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertIn("model", result.stderr)
                    self.assertEqual(out.read_text(), "saved worksheet")

    def test_invalid_gzip_and_duplicate_json_keys(self):
        import gzip
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            text, model = root/"input", root/"invalid.json.gz"
            text.write_text("fly")
            blob = gzip.compress(b"dummy")
            broken_block = blob[:10] + bytes([7]) + blob[11:]
            valid = json.dumps(train([(["fly"], ["VERB"])]))
            duplicate_key = valid[:-1] + ', "format":"margin-tagger-1"}'
            for content in [broken_block, gzip.compress(duplicate_key.encode())]:
                model.write_bytes(content)
                result = subprocess.run([sys.executable, str(ROOT/"tagger.py"), "tag", model, text],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_single_class_and_optional_source(self):
        model = train([(["a"], ["X"])])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"old.json"
            path.write_text(json.dumps(model))
            self.assertEqual(load_model(path), model)
