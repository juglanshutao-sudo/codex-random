"""An unsuccessful command must distinguish old evidence from its own."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, "ledger.py", *args], text=True, capture_output=True, cwd=ROOT)


class ReceiptTest(unittest.TestCase):
    def test_unwritten_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proof.json"
            self.assertEqual(run("solve", "examples/production.once", "-o", out).returncode, 0)
            original = out.read_bytes()
            for args, status in [(("solve", "examples/production.once", "--work", "1"), 3),
                                 (("check", "examples/double.once"), 2)]:
                result = run(*args, "-o", out)
                self.assertEqual(result.returncode, status)
                self.assertIn("本次未生成证书", result.stderr)
                self.assertIn(str(out), result.stderr)
                self.assertEqual(original, out.read_bytes())
                self.assertNotIn("本次未生成证书", run(*args).stderr)
            out.unlink()
            self.assertEqual(run("check", "examples/double.once", "-o", out).returncode, 2)
            self.assertFalse(out.exists())
