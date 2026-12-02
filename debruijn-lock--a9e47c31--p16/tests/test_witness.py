import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_kernel import ROOT, cli


class ReplayTests(unittest.TestCase):
    def replay(self, report, source, steps):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "witness.json"
            path.write_text(report, encoding="utf-8")
            return subprocess.run([sys.executable, str(ROOT / "witness.py"), str(path),
                                   "--steps", str(steps)], input=source, text=True, capture_output=True)

    def test_shipped_trace(self):
        result = self.replay((ROOT / "evidence/successor.json").read_text(),
                             (ROOT / "examples/successor.lambda").read_text(), 3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("verified 3", result.stdout)

    def test_altered_inner_field_located(self):
        source = "(λx.x) a"
        report = json.loads(cli("--json", source).stdout)
        report["trace"][0]["after"]["db"] = "$x"
        result = self.replay(json.dumps(report), source, 1)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("trace[0].after.db", result.stderr)

    def test_source_binding_and_budget(self):
        result = self.replay(cli("--json", "λa.a").stdout, "λb.b", 0)
        self.assertEqual(result.returncode, 0, result.stderr)
        other = self.replay(cli("--json", "y").stdout, "x", 0)
        self.assertEqual(other.returncode, 1)
        source = "(λx.x) a"
        partial = cli("--json", "--steps", "0", source).stdout
        self.assertEqual(self.replay(partial, source, 0).returncode, 0)
        self.assertEqual(self.replay(partial, source, 1).returncode, 1)

    def test_boolean_and_duplicate_fields(self):
        data = json.loads(cli("--json", "x").stdout)
        data["steps"] = False
        self.assertEqual(self.replay(json.dumps(data), "x", 0).returncode, 1)
        result = self.replay('{"trace": 0,"trace": []}', "x", 0)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate", result.stderr)

    def test_non_json_numbers_rejected_as_invalid_input(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                result = self.replay(constant, "x", 0)
                self.assertEqual(result.returncode, 2)
                self.assertIn("invalid JSON", result.stderr)
