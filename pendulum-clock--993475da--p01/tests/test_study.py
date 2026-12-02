import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class StudyTests(unittest.TestCase):
    def test_case_writes_trace_and_fair_work_table(self):
        with TemporaryDirectory() as directory:
            script = Path(__file__).resolve().parents[1] / 'study.py'
            result = subprocess.run(
                [sys.executable, script, 'case', '--amplitude', '2.5',
                 '--periods', '8', '--calls', '32', '--out', directory],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (Path(directory) / 'runs.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 3)
            self.assertEqual({int(row['force_calls']) for row in rows}, {256})
            self.assertEqual(len({row['common_crossing_ordinal'] for row in rows}), 1)
            with (Path(directory) / 'trajectory.csv').open() as f:
                trace = list(csv.DictReader(f))
            self.assertEqual(len(trace), 256 + 255 + 64 + 3)
