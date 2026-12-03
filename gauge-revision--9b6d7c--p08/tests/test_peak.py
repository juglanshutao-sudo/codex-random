import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HandoffPeak(unittest.TestCase):
    def check(self, modified=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            src = root / 'input'
            shutil.copytree(ROOT / 'examples/handoff', src)
            if modified:
                # h=2 now drops by 2 and h=4 gains 2. First change occurs at 02:00.
                (src / 'b.csv').write_text('stage,flow\n0,0\n2,2\n4,10\n')
                obs = src / 'observations.csv'
                obs.write_text(obs.read_text().replace('02:00:00Z,3', '02:00:00Z,2'))
            out = root / 'out'
            result = subprocess.run([sys.executable, '-B', str(ROOT / 'gauge.py'), '--station', '001',
                                     '--timeline', str(src/'timeline.csv'), '--observations',
                                     str(src/'observations.csv'), '--cadence-minutes', '60',
                                     '--out', str(out)], text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Peak magnitude 2 m3/s at 2000-01-01T02:00:00Z', result.stdout)
            self.assertIn('signed change (new minus old) -2 m3/s', result.stdout)
            peak = json.loads((out/'summary.json').read_text())['peak_change']
            self.assertEqual((peak['delta_q'], peak['magnitude_q']), ('-2', '2'))
            with (out/'samples.csv').open(newline='') as src:
                rows = list(csv.DictReader(src))
            self.assertEqual(rows[2]['delta_q'], '2' if modified else '-2')
            self.assertEqual((rows[4]['new_domain_min'], rows[4]['new_domain_max'],
                              rows[4]['new_outside_direction']), ('0', '4', 'above'))
            with (out/'affected.csv').open(newline='') as src:
                runs = list(csv.DictReader(src))
            self.assertEqual((runs[0]['peak_delta_q'], runs[0]['peak_magnitude_q']), ('-2', '2'))

    def test_decreasing_peak(self):
        self.check()

    def test_tied_positive_and_negative(self):
        self.check(True)
