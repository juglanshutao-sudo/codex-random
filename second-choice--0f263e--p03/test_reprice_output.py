import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
TABLES = ('repriced-replicates.csv', 'repriced-summary.csv', 'frozen-crossings.csv', 'oracle-frontier.csv')


class RepriceOutputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        data = json.loads((ROOT / 'design.json').read_text())
        data.update(replicates=2, train_slots=30, test_days=5, regimes=data['regimes'][:1])
        self.design = self.work / 'small.json'
        self.design.write_text(json.dumps(data))
        self.out = self.work / 'report'

    def run_cli(self, fees):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'reprice.py'), '--design',
                               str(self.design), '--fees', fees, '--out', str(self.out)],
                              capture_output=True, text=True)

    def test_small_positive_fee_interval_has_complete_frontier(self):
        result = self.run_cli('0,1e-13')
        self.assertEqual(result.returncode, 0, result.stderr)
        with (self.out / TABLES[-1]).open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(min(float(row['low_fee']) for row in rows), 0.0)
        self.assertEqual(max(float(row['high_fee']) for row in rows), 1e-13)
        self.assertTrue(all((self.out / name).stat().st_size for name in TABLES))

    def test_unusable_destination_preserves_previous_tables(self):
        self.out.mkdir()
        for name in TABLES[:-1]:
            (self.out / name).write_bytes(b'previous report')
        (self.out / TABLES[-1]).mkdir()
        self.assertNotEqual(self.run_cli('0,1').returncode, 0)
        self.assertTrue(all((self.out / name).read_bytes() == b'previous report' for name in TABLES[:-1]))


if __name__ == '__main__':
    unittest.main()
