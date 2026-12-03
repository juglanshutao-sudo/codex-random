import csv
import subprocess
import sys
import unittest
from decimal import localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from queue_model import seconds, ticks


class Precision(unittest.TestCase):
    def test_decimal_context_and_grid(self):
        with localcontext() as ctx:
            ctx.prec = 3
            for token in ['0.00e-10000000', '-1e-6', '999999999999.999999', '1.00000000000000000000000000000']:
                self.assertEqual(ticks(seconds(ticks(token))), ticks(token))
            for token in ['1.00000000000000000000000000001', '1e-99999999', '1.0000001']:
                with self.assertRaisesRegex(ValueError, 'multiple'):
                    ticks(token)

    def test_trace_roundtrip(self):
        with TemporaryDirectory() as d:
            base = Path(d)
            path = base / 'input.csv'
            header = 'arrival,service,a,b,tie\n'
            arrivals = ['100000000000.000001', '100000000000.000002']
            path.write_text(header + ''.join(f'{t},1,0,1,0\n' for t in arrivals))
            cmd = [sys.executable, '-B', str(Path(__file__).with_name('lab.py')), 'replay', str(path),
                   '--out', d]
            subprocess.run(cmd, check=True, capture_output=True)
            with (base / 'stale.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([r['arrival'] for r in rows], arrivals)
            self.assertEqual(rows[-1]['wait'], '0.999999')
            self.assertEqual(rows[-1]['finish'], '100000000002.000001')
            path.write_text(header + '1.00000000000000000000000000001,1,0,1,0\n')
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('input.csv:2:', result.stderr)
