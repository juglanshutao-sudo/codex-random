import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from litmus import parse_json
from model import replay

ROOT = Path(__file__).resolve().parent


class StrictInputTests(unittest.TestCase):
    def test_three_duplicate_entry_points(self):
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp) / "program.json"
            src.write_text('{"memory":{"x":0,"x":7},"threads":[[["read","x","r"]]]}')
            receipt = Path(temp) / "receipt.json"
            receipt.write_text((ROOT / "demo/sb-00.json").read_text().replace(
                '"model": "TSO"', '"model": "SC", "model": "TSO"'))
            for args, key in [
                (["compare", src], "x"),
                (["witness", ROOT / "examples/sb.json", "TSO", "--pick",
                  '{"T0.rax":1,"T0.rax":0,"T1.rax":0}'], "T0.rax"),
                (["replay", receipt], "model")
            ]:
                p = subprocess.run([sys.executable, "-B", str(ROOT / "litmus.py"), *map(str,args)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, "")
                self.assertIn(f"duplicate JSON field {key!r}", p.stderr)

    def test_nonstandard_json_and_unknown_receipt_field(self):
        for token in ["NaN", "Infinity", "-Infinity"]:
            with self.assertRaisesRegex(ValueError, "invalid JSON constant"):
                parse_json(token)
        receipt = json.loads((ROOT / "demo/sb-00.json").read_text())
        receipt["initial_memory"] = {"x": 77}
        with self.assertRaisesRegex(ValueError, "exactly"):
            replay(receipt)
