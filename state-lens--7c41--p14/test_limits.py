import json
from pathlib import Path
import tempfile
import unittest

from test_state_lens import cli
import state_lens as lens


def review_model():
    alphabet = [f"s{i}" for i in range(64)]
    rows = {str(i): {s: {"next": str((i + 1) % 1024), "out": str(i)} for s in alphabet}
            for i in range(1024)}
    return {"alphabet": alphabet, "initial": "0", "states": rows}


def encode(model):
    return json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "backslashreplace")


def boundary_model():
    model = {"alphabet": ["雪"], "initial": "a",
             "states": {"a": {"雪": {"next": "a", "out": "🌙\ud800"}}}}
    model["states"]["a"]["雪"]["out"] += "x" * (lens.MAX_BYTES - len(encode(model)))
    return model


class TableLimits(unittest.TestCase):
    def round_trip(self, model):
        source = encode(model)
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "model.json"
            original.write_bytes(source)
            result = cli("minimize", original, "--table")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertLessEqual(len(result.stdout.encode()), lens.MAX_BYTES)
            checked = cli("compare", original, "-", stdin=result.stdout)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertTrue(json.loads(checked.stdout)["equivalent"])
        return json.loads(result.stdout)

    def test_review_model(self):
        model = review_model()
        self.assertEqual(len(encode(model)), 2149959)
        self.assertEqual(len(self.round_trip(model)["states"]), 1024)

    def test_exact_utf8_byte_limit(self):
        model = boundary_model()
        self.assertEqual(len(encode(model)), lens.MAX_BYTES)
        self.assertEqual(self.round_trip(model), model)
        self.assertEqual(lens.minimize(model)["machine"], model)
