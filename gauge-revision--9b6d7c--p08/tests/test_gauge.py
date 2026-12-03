"""Independent expectations exercised via the public CLI."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def records(path):
    with path.open(newline='', encoding='utf-8') as source:
        return list(csv.DictReader(source))


class Comparison(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.inputs = self.work / 'demo'
        shutil.copytree(ROOT / 'examples/demo', self.inputs)
        self.out = self.work / 'output'

    def edit(self, name, before, after):
        file = self.inputs / name
        s = file.read_text()
        self.assertIn(before, s)
        file.write_text(s.replace(before, after))

    def execute(self, *extra, error=None, directory=None):
        inputs = directory or self.inputs
        cmd = [sys.executable, '-B', str(ROOT / 'gauge.py'), '--station', '01010000',
               '--timeline', str(inputs / 'timeline.csv'), '--observations', str(inputs / 'observations.csv'),
               '--cadence-minutes', '60', '--out', str(self.out), *extra]
        result = subprocess.run(cmd, text=True, capture_output=True)
        if error:
            self.assertEqual(2, result.returncode, result.stderr)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(0, result.returncode, result.stderr)
        return result

    def test_manual_workbook(self):
        self.execute()
        actual = records(self.out / 'samples.csv')
        expected = records(ROOT / 'tests/expected_demo.csv')
        self.assertEqual(len(expected), len(actual))
        for row, reference in zip(actual, expected):
            self.assertEqual(row['time_utc'][11:13], reference.pop('hour'))
            self.assertEqual({k: row[k] for k in reference}, reference)
        self.assertEqual([actual[2][k] for k in ('old_h_lo', 'old_q_lo', 'old_h_hi', 'old_q_hi')],
                         ['0.51', '82', '0.52', '85'])
        self.assertEqual([actual[2][k] for k in ('new_h_lo', 'new_q_lo', 'new_h_hi', 'new_q_hi')],
                         ['0.51', '83', '0.52', '87'])
        self.assertAlmostEqual(float(actual[2]['delta_pct']), 100 * 1.5 / 83.5)
        segments = records(self.out / 'affected.csv')
        self.assertEqual([(s['first_utc'][11:13], s['last_utc'][11:13], s['samples'],
                           s['peak_delta_q']) for s in segments],
                         [('02', '04', '3', '10'), ('08', '08', '1', '2'), ('10', '11', '2', '4')])
        summary = json.loads((self.out / 'summary.json').read_text())
        self.assertEqual(summary['peak_change'], {'time_utc': '2000-06-01T04:00:00Z', 'delta_q': '10', 'magnitude_q': '10'})
        self.assertEqual((summary['same'], summary['changed'], summary['unavailable']), (3, 6, 3))

    def test_identical_versions(self):
        file = self.inputs / 'timeline.csv'
        header, old, *_ = file.read_text().splitlines()
        file.write_text('\n'.join([header, old, old.replace(',old,', ',new,')]) + '\n')
        self.execute()
        comparable = [r for r in records(self.out / 'samples.csv') if r['comparison'] != 'unavailable']
        self.assertEqual(len(comparable), 11)
        self.assertEqual({r['delta_q'] for r in comparable}, {'0'})
        self.assertEqual(records(self.out / 'affected.csv'), [])

    def test_window_and_offset(self):
        self.execute('--start', '2000-05-31T22:00:00-04:00', '--until', '2000-06-01T03:00:00Z')
        rows = records(self.out / 'samples.csv')
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['new_rating'], rows[0]['delta_q']), ('TEACH-1', '1.5'))

    def test_zero_base_and_negative_signed_peak(self):
        self.edit('5_0_excerpt.csv', '0.50,80', '0.50,0')
        self.edit('teaching_revision.csv', '0.50,80', '0.50,-15')
        self.execute()
        row = records(self.out / 'samples.csv')[7]
        self.assertEqual((row['delta_q'], row['delta_pct'], row['pct_status']), ('-15', '', 'zero_base'))
        self.assertEqual(json.loads((self.out / 'summary.json').read_text())['peak_change']['delta_q'], '-15')

    def test_field_measurement_outside_excerpt(self):
        self.execute(directory=ROOT / 'examples/field-check')
        row, = records(self.out / 'samples.csv')
        self.assertEqual((row['stage'], row['old_status'], row['new_status'], row['delta_q']),
                         ('4', 'outside', 'outside', ''))

    def test_below_minimum_and_tied_maximum(self):
        self.edit('observations.csv', '00:00:00Z,0.50', '00:00:00Z,0.49')
        self.edit('observations.csv', '03:00:00Z,0.54', '03:00:00Z,0.60')
        self.execute()
        rows = records(self.out / 'samples.csv')
        self.assertEqual(rows[0]['old_status'], 'outside')
        self.assertEqual(json.loads((self.out / 'summary.json').read_text())['peak_change']['time_utc'],
                         '2000-06-01T03:00:00Z')

    def test_reject_overlap(self):
        self.edit('timeline.csv', '00:00:00Z,2000-06-01T02', '00:00:00Z,2000-06-01T03')
        self.execute(error='overlapping')
        self.assertFalse(self.out.exists())

    def test_reject_duplicate_instant(self):
        self.edit('observations.csv', '2000-06-01T01:00:00Z', '2000-05-31T20:00:00-04:00')
        self.execute(error='duplicate sample')

    def test_reject_duplicate_height(self):
        self.edit('5_0_excerpt.csv', '0.52,85', '0.51,85')
        self.execute(error='strictly increase')

    def test_reject_unit_mismatch(self):
        self.edit('observations.csv', 'ft,demo-local', 'm,demo-local')
        self.execute(error='units/datum')

    def test_reject_duplicate_shift(self):
        self.edit('teaching_revision.csv', 'stage,flow', 'stage,flow,SHIFT')
        self.execute(error='expected columns')

    def test_reject_invalid_observation(self):
        self.edit('observations.csv', '0.515', 'NaN')
        self.execute(error='invalid decimal')
        self.assertFalse(self.out.exists())

    def test_reject_timezone_free_time(self):
        self.edit('observations.csv', '2000-06-01T02:00:00Z', '2000-06-01T02:00:00')
        self.execute(error='time zone')

    def test_existing_output_is_preserved(self):
        self.out.mkdir()
        sentinel = self.out / 'keep.txt'
        sentinel.write_text('original')
        self.execute(error='already exists')
        self.assertEqual(sentinel.read_text(), 'original')
