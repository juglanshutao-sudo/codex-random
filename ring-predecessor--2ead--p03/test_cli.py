"""Regression checks through the same command-line interface used for research."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).with_name("ring.py")


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


class RingCLI(unittest.TestCase):
    def test_saved_examples(self):
        for name, args in [
            ("observed", ["count", "110", "0011", "--repeat", "2", "--witness"]),
            ("million", ["count", "90", "0", "--repeat", "1000000"]),
            ("rule110-n4", ["census", "110", "4", "--by-target"]),
        ]:
            with self.subTest(name=name):
                result = run(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = json.loads((SCRIPT.parent/"examples"/(name+".json")).read_text())
                self.assertEqual(json.loads(result.stdout), expected)

    def test_errors(self):
        for args in [("count", "-1", "1"), ("count", "256", "11"),
                     ("count", "20", ""), ("count", "0", "102"),
                     ("count", "20", "01", "--repeat", "0"), ("census", "2", "0"),
                     ("census", "2", "17"), ("count", "0", "0", "--repeat", "100001", "--witness")]:
            with self.subTest(args=args):
                result = run(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("error:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_exact_large_integer(self):
        # 2^16000 has more than Python's default 4300-digit conversion limit.
        from decimal import Decimal
        result = run("count", "0", "0", "--repeat", "16000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Decimal(json.loads(result.stdout)["closed"]), Decimal(2**16000))

    def test_absent_and_single_cell(self):
        absent = json.loads(run("count", "110", "0001", "--witness").stdout)
        self.assertEqual([absent[k] for k in ("closed", "open", "witness", "replay")],
                         ["0", "3", None, None])
        singleton = json.loads(run("count", "204", "1", "--witness").stdout)
        self.assertEqual(singleton["witness"], "1")


if __name__ == "__main__":
    unittest.main()
