"""Certificate reader regressions reported in the V1 external product review."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class CertificateReader(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parent
        self.original = (self.root / "examples/rebind.certificate.json").read_text()

    def replay(self, certificate):
        return subprocess.run([sys.executable, "-B", "atoms.py", "replay", "examples/rebind.nom", "-"],
                              cwd=self.root, input=certificate, capture_output=True, text=True)

    def test_duplicate_at_top_and_in_object_inside_array(self):
        for needle, duplicate, key in [('"status":', '"status":"unsatisfiable", "status":', "status"),
                                       ('"rule":', '"rule":"bind", "rule":', "rule")]:
            with self.subTest(key=key):
                result = self.replay(self.original.replace(needle, duplicate, 1))
                self.assertEqual(result.returncode, 2)
                self.assertIn("duplicate", result.stderr)
                self.assertIn(key, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_giant_number_is_an_input_error(self):
        result = self.replay('{"n":' + '9' * 5000 + '}')
        self.assertEqual(result.returncode, 2)
        self.assertIn("integer", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_reordered_distinct_keys_and_ordinary_mismatch(self):
        rearranged = json.dumps(json.loads(self.original), sort_keys=True)
        self.assertEqual(self.replay(rearranged).returncode, 0)
        self.assertEqual(self.replay('{"n":99}').returncode, 1)
