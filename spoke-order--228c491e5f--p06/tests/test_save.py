import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def call(*args):
    return subprocess.run([sys.executable, "spoke_order.py", *args], cwd=ROOT,
                          text=True, capture_output=True)


class SavedDecision(unittest.TestCase):
    def test_preserve_on_failure_and_reopen(self):
        base = ["confirm", "examples/rear.json", "examples/stock.csv", "--by", "Lee"]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "decision.json")
            self.assertEqual(call(*base, "--left", "A14-294", "--output", out).returncode, 0)
            data = out.read_bytes()
            self.assertEqual(call(*base, "--output", out).returncode, 2)
            self.assertEqual(out.read_bytes(), data)
            self.assertEqual(call("order", base[1], base[2], out).returncode, 0)

    def test_both_recommendations_on_text_revision(self):
        result = call("compare", "examples/rear.json", "examples/replacement.json", "examples/stock.csv")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count("建议料号"), 4)

    def test_ideal_remeasurement_priorities(self):
        result = call("remeasure", "examples/rear.json", "examples/stock.csv", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)["left"]
        self.assertEqual(rows[0]["field"], "erd_mm")
        self.assertEqual(rows[0]["suggested_sku"], "A14-294")
        self.assertGreater(rows[0]["shrink_mm"], .75)
