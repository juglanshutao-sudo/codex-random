"""Regression for a derived numerator wider than Python's input conversion budget."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecimalRoundTrip(unittest.TestCase):
    def test_4299_digit_weights_export_and_verify_4301_digit_numerator(self):
        n = 12
        weights = ["9" * 4298 + "8"] + ["9" * 4299] * (n-1)
        nodes = [str(i) for i in range(n)]
        edges = [f'{{"id":"e{i}","from":"{i}","to":"{(i+1)%n}","weight":{weight}}}'
                 for i, weight in enumerate(weights)]
        env = dict(os.environ, PYTHONINTMAXSTRDIGITS="4300")
        with tempfile.TemporaryDirectory() as directory:
            graph = Path(directory) / "graph.json"
            graph.write_text('{"nodes":' + json.dumps(nodes) + ',"edges":[' + ','.join(edges) + ']}')
            solve = subprocess.run([sys.executable, "-B", "tempo.py", "solve", str(graph), "--json"],
                                   cwd=ROOT, env=env, text=True, capture_output=True)
            self.assertEqual(0, solve.returncode, solve.stderr)
            cert = json.loads(solve.stdout, parse_int=str)
            self.assertEqual("11" + "9" * 4297 + "87", cert["mean"]["numerator"])
            self.assertEqual("12", cert["mean"]["denominator"])
            check = subprocess.run([sys.executable, "-B", "proof.py", str(graph), "-"],
                                   cwd=ROOT, env=env, text=True, input=solve.stdout, capture_output=True)
            self.assertEqual(0, check.returncode, check.stderr)
            self.assertIn("steps=12 inequalities=12", check.stdout)
