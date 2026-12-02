import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from model import draw_parents


class ReviewRegressions(unittest.TestCase):
    def test_rounding_cannot_select_zero_tail(self):
        weights = [.1] * 10 + [0.] * 3
        self.assertEqual(draw_parents(weights, [math.nextafter(1., 0.)]), [9])

    def inspect(self, source, *args):
        cli = Path(__file__).with_name("lens.py")
        return subprocess.run([sys.executable, "-B", cli, "inspect", source, *args],
                              capture_output=True, text=True)

    def test_input_survives_aliases(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "in.json"
            payload = b'{"observations":[1,0],"reliability":0.9}'
            source.write_bytes(payload)
            hard, symbolic = Path(temp) / "hard.csv", Path(temp) / "symbolic.csv"
            os.link(source, hard)
            symbolic.symlink_to(source)
            for alias in (source, hard, symbolic):
                with self.subTest(alias=alias):
                    result = self.inspect(source, "--trace", alias)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("same file", result.stderr)
                    self.assertEqual(source.read_bytes(), payload)

    def test_oversized_integer_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "huge.json"
            source.write_text(json.dumps({"observations": [0], "reliability": 10**400}))
            result = self.inspect(source)
            self.assertEqual(result.returncode, 2)
            self.assertIn("reliability must be in (0, 1)", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
