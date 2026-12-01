import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "ratio_foundry.py"), *args], input=stdin,
                          cwd=ROOT, capture_output=True, text=True)


class CLI(unittest.TestCase):
    def test_saved_and_reopened(self):
        with tempfile.TemporaryDirectory() as path:
            for fmt, parse in (("json", json.load), ("csv", lambda f: list(csv.DictReader(f)))):
                result = cli("examples/catalog-3938.json", "--format", fmt)
                self.assertEqual(result.returncode, 0, result.stderr)
                saved = Path(path) / f"catalog.{fmt}"
                saved.write_text(result.stdout)
                with saved.open() as f:
                    doc = parse(f)
                if fmt == "json":
                    best = doc["frontier"][-1]["witnesses"][0]
                else:
                    self.assertIn(best["reduction"], {w["reduction"] for w in doc})
                    self.assertTrue(all(json.loads(w["pairs"]) for w in doc))

    def test_published_examples(self):
        speed = cli("examples/ryan-speedup.json", "--format", "json")
        self.assertEqual(speed.returncode, 0)
        self.assertEqual(Fraction(json.loads(speed.stdout)["frontier"][0]["witnesses"][0]
                                  ["signed_output_per_input"]) * 30, 360)
        clock = cli("examples/sidereal.json", "--format", "json")
        self.assertEqual(json.loads(clock.stdout)["frontier"][0]["best_ratios"], {"4029/4018": 1})
        self.assertIn("infeasible", cli("examples/impossible-direction.json").stdout)

    def test_errors_and_no_partial_results(self):
        for bad in ['{"stock":{"20":2,"20":3},"target":"1"}',
                    '{"stock":{"20":true},"target":2}', '{"stock":{"020":2},"target":1}',
                    '{"stock":{"20":2},"target":0.1}', '{"stock":{"20":2},"target":"0"}',
                    '{"stock":{"20":2},"target":"1/0"}', '{"stock":{"20":2},"target":2,"directon":"same"}']:
            with self.subTest(bad=bad):
                result = cli("-", stdin=bad)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertNotIn("Traceback", result.stderr)
        exhausted = cli("examples/catalog-3938.json", "--budget", "10")
        self.assertEqual((exhausted.returncode, exhausted.stdout), (3, ""))
        self.assertIn("10", exhausted.stderr)
