from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent

class OutputTests(unittest.TestCase):
    def test_alias_and_overflow_preserve_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            trace = Path(d) / 'trace.csv'
            ledger = Path(d) / 'ledger.csv'
            original = (ROOT / 'demo.csv').read_bytes()
            trace.write_bytes(original)
            os.link(trace, ledger)
            def run(price):
                return subprocess.run([sys.executable, '-B', str(ROOT / 'tierturn.py'), 'replay',
                    str(trace), '--capacity', '1', '--margin', '1', '--price', price,
                    '--ledger', str(ledger)], capture_output=True)
            self.assertEqual(run('1').returncode, 2)
            self.assertEqual(trace.read_bytes(), original)
            ledger.unlink()
            ledger.write_text('prior evidence')
            self.assertEqual(run('1e308').returncode, 2)
            self.assertEqual(ledger.read_text(), 'prior evidence')
