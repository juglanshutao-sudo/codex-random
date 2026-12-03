import json
import os
import subprocess
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from obst import solve

HERE = Path(__file__).resolve().parent


class CliBoundaries(unittest.TestCase):
    def run_json(self, text):
        env = dict(os.environ, PYTHONIOENCODING="utf-8:strict")
        run = subprocess.run([sys.executable, "-B", str(HERE / "obst.py"), "-"],
                             input=text.encode("ascii"), capture_output=True, env=env)
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        return json.loads(run.stdout, parse_int=lambda s: int(Decimal(s)))

    def test_computed_integer_growth(self):
        digits = "9" * 4300
        value = 10**4300 - 1
        for q0, q0_value in [(digits, value), ("1", 1)]:
            data = '{"keys":[0],"p":[' + digits + '],"q":[' + q0 + ',0]}'
            out = self.run_json(data)
            total = value + q0_value
            self.assertEqual(out["weight"], total)
            self.assertEqual(out["tree_cost"], total)
            self.assertEqual(out["weighted_comparisons"], total)
            self.assertEqual(out["dummy_visit_cost"], total + q0_value)
            self.assertEqual(out["mean"], "1")

    def test_long_fraction_and_input_beyond_default_limit(self):
        digits = "9" * 4800
        data = '{"keys":[1,2],"p":[' + digits + ',2],"q":[0,0,0]}'
        expected = Fraction(10**4800 + 3, 10**4800 + 1)
        expected_text = f"{Decimal(expected.numerator):f}/{Decimal(expected.denominator):f}"
        self.assertEqual(self.run_json(data)["mean"], expected_text)
        self.assertEqual(solve(dict(keys=[1,2], p=[10**4800 - 1, 2], q=[0,0,0]))["mean"], expected_text)

    def test_escaped_surrogates_and_multilingual_keys_roundtrip(self):
        keys = sorted(["é", "雪", "🦊", chr(0xd800), chr(0xdfff)])
        out = self.run_json(json.dumps(dict(keys=keys, p=[1]*len(keys), q=[0]*(len(keys)+1))))
        observed = sorted(node["key"] for node in out["tree"]["nodes"] if "key" in node)
        self.assertEqual(observed, keys)
