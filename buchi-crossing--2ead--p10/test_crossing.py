import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "crossing.py"), *args],
                          cwd=ROOT, text=True, capture_output=True)


class Decisions(unittest.TestCase):
    def test_accepting_marks_at_different_times(self):
        result = cli("solve", "examples/alternating.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["verdict"], "nonempty")

    def test_all_reachable_components_explain_rejection(self):
        result = cli("solve", "examples/empty.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "empty")
        self.assertEqual(len(report["components"]), 4)
        self.assertTrue(all(c["excluded_by"] for c in report["components"]))
        self.assertEqual({r for c in report["components"] for r in c["excluded_by"]},
                         {"no cycle", "no left acceptance", "no right acceptance"})

    def test_missing_input_is_actionable(self):
        result = cli("solve", "missing-input.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing-input.json", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
