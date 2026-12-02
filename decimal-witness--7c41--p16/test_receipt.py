"""Public CLI regression checks for receipt validation."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def call(*args):
    return subprocess.run([sys.executable, "-B", ROOT / "witness.py", *args],
                          text=True, capture_output=True)


class Receipt(unittest.TestCase):
    def test_explicit_null(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            null = root / "null.json"
            null.write_text("null")
            good = ROOT / "examples/even.json"
            src = ROOT / "examples/settlement.dw"
            rec = root / "receipt.json"
            self.assertEqual(call("run", src, "--save", rec).returncode, 0)
            doc = json.loads(rec.read_text())
            doc["initial"] = None
            rec.write_text(json.dumps(doc))
            for args in [("run",src,"--context",null), ("compare",src,null,good),
                         ("compare",src,good,null), ("replay",rec)]:
                with self.subTest(cmd=args[0]):
                    res = call(*args)
                    self.assertEqual(res.returncode, 2, res.stdout)
                    self.assertIn("context must be an object", res.stderr)

    def test_first_difference_location(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tampered.json"
            receipt = json.loads((ROOT / "evidence/trap-receipt.json").read_text())
            for kind, pointer, text in [
                ("type", "/report/steps/0/line", "expected 1, got true"),
                ("missing", "/report/steps/0/context", "missing"),
                ("extra", "/report/steps/0/context/a~1b~0c", "unexpected"),
                ("short", "/report/steps/4", "missing"),
                ("array", "/report/steps/4/raised/0", "source line 5")
            ]:
                doc = json.loads(json.dumps(receipt))
                steps = doc["report"]["steps"]
                if kind == "type": steps[0]["line"] = True
                if kind == "missing": del steps[0]["context"]
                if kind == "extra": steps[0]["context"]["a/b~c"] = False
                if kind == "short": steps.pop()
                if kind == "array": steps[-1]["raised"][0] = "Rounded"
                path.write_text(json.dumps(doc))
                result = call("replay", path)
                with self.subTest(kind=kind):
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(pointer, result.stderr)
                    self.assertIn(text, result.stderr)

    def test_verified_signal_history(self):
        receipt = ROOT / "evidence/settlement-receipt.json"
        result = call("signal", receipt, "Rounded")
        self.assertEqual(result.returncode, 0, result.stderr)
        history = json.loads(result.stdout)
        self.assertEqual([(e["line"],e["event"]) for e in history["events"]],
                         [(2,"set"),(3,"raised again"),(4,"cleared"),(5,"set"),
                          (7,"raised again"),(8,"raised again")])
        self.assertTrue(history["final_sticky"])
        trapped = call("signal", ROOT / "evidence/trap-receipt.json", "Rounded")
        self.assertEqual(json.loads(trapped.stdout)["events"][-1]["trap"], "Inexact")
        self.assertEqual(call("signal",receipt,"unknown").returncode, 2)
        with tempfile.TemporaryDirectory() as folder:
            doc = json.loads(receipt.read_text())
            doc["report"]["sticky"] = []
            bad = Path(folder) / "bad.json"
            bad.write_text(json.dumps(doc))
            self.assertEqual(call("signal",bad,"Rounded").returncode, 2)
