"""CLI boundary found by independent reviewer P15."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class NumberBoundaries(unittest.TestCase):
    def test_model_bound_and_aggregates(self):
        cli = Path(__file__).with_name("prefix.py").resolve()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, raw, frame = (root / n for n in ["model", "raw", "frame"])
            raw.write_bytes(bytes([0, 1, 1]))
            nines = "9" * 4300
            model.write_text('{"00":' + nines + ',"01":' + nines + '}')
            def run(*args):
                return subprocess.run([sys.executable, "-B", cli, *args], capture_output=True,
                                      env=dict(os.environ, PYTHONINTMAXSTRDIGITS="640"))
            book = run("book", model, "--max-bits", "1")
            self.assertEqual(book.returncode, 0, book.stderr[:160])
            report = json.loads(book.stdout, parse_int=str)
            self.assertEqual(report["symbol_count"], "1"+"9"*4299+"8")
            self.assertEqual(report["payload_bits"], report["symbol_count"])
            self.assertEqual(report["symbols"][0]["cost_bits"], nines)
            packed = run("pack", raw, frame, "--counts", model, "--max-bits", "1")
            self.assertEqual(packed.returncode, 0, packed.stderr[:160])
            self.assertEqual(json.loads(packed.stdout)["payload_bits"], 3)
            previous = frame.read_bytes()
            for invalid in ['{"00":1' + "0"*4300 + '}', "["*1200 + "]"*1200]:
                model.write_text(invalid)
                for args in [("book", model), ("pack", raw, frame, "--counts", model)]:
                    bad = run(*args)
                    self.assertEqual((bad.returncode, bad.stdout), (2, b""))
                    self.assertNotIn(b"Traceback", bad.stderr)
                self.assertEqual(previous, frame.read_bytes())
