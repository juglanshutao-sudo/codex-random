"""Public CLI reconciliation against hand-counted time slots."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Reconciliation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.src = self.work / 'input'
        self.out = self.work / 'out'
        shutil.copytree(ROOT / 'examples/handoff', self.src)

    def run_case(self, start='2000-01-01T00:00:00Z', until='2000-01-01T10:00:00Z'):
        cmd = [sys.executable, '-B', str(ROOT / 'gauge.py'), '--station', '001', '--timeline',
               str(self.src/'timeline.csv'), '--observations', str(self.src/'observations.csv'),
               '--cadence-minutes', '60', '--out', str(self.out)]
        for flag, value in [('--start', start), ('--until', until)]:
            if value is not None:
                cmd.extend([flag, value])
        proc = subprocess.run(cmd, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads((self.out/'summary.json').read_text())

    def rows(self, name):
        with (self.out/name).open(newline='') as f:
            return list(csv.DictReader(f))

    def test_handoffs_and_counts(self):
        summary = self.run_case()
        rows = self.rows('coverage.csv')
        self.assertEqual([r['new_timeline_row'] for r in rows], ['3', '4', '5'])
        self.assertEqual([(r['expected'], r['on_grid'], r['missing']) for r in rows],
                         [('2', '1', '1'), ('3', '2', '1'), ('5', '4', '1')])
        self.assertEqual([(r['period'], r['first_missing_utc'][11:13]) for r in self.rows('gaps.csv')],
                         [('P01', '00'), ('P02', '04'), ('P03', '09')])
        self.assertEqual((rows[2]['missing_stage'], rows[2]['new_outside'], rows[2]['old_outside']),
                         ('1', '1', '1'))
        for r in rows:
            self.assertEqual(int(r['expected']), int(r['on_grid']) + int(r['missing']))
            self.assertEqual(int(r['observed']), int(r['changed']) + int(r['same']) + int(r['unavailable']))
        self.assertEqual(summary['coverage']['periods'], 3)
        at_five = next(r for r in self.rows('samples.csv') if r['time_utc'][11:13] == '05')
        self.assertEqual([at_five[k] for k in ('source_row','period','new_table','new_timeline_row')],
                         ['3','P03','b.csv','5'])
        self.assertIn('有符号差为 -2 m3/s', (self.out / 'impact.md').read_text())

    def test_off_grid_sample_does_not_fill_missing_slot(self):
        path = self.src / 'observations.csv'
        path.write_text(path.read_text() + '001,2000-01-01T04:25:00Z,3,m,local\n')
        summary = self.run_case()
        self.assertEqual((summary['samples'], summary['changed'], summary['coverage']['missing'],
                          summary['coverage']['off_grid']), (8, 4, 3, 1))
        row = next(r for r in self.rows('samples.csv') if r['time_utc'].endswith('04:25:00Z'))
        self.assertEqual((row['grid_position'], row['delta_q']), ('off_grid', '-2'))

    def test_boundary_between_grid_times(self):
        path = self.src / 'timeline.csv'
        # Leave a 75-minute uncovered new-edition period crossing the 05:00 grid slot.
        lines = path.read_text().splitlines()
        lines[3] = lines[3].replace('05:00:00Z', '04:45:00Z')
        lines[4] = lines[4].replace('05:00:00Z', '06:00:00Z')
        path.write_text('\n'.join(lines) + '\n')
        self.run_case()
        gap = next(r for r in self.rows('coverage.csv') if not r['new_rating'])
        self.assertEqual((gap['expected'], gap['on_grid'], gap['new_no_rating'], gap['unavailable']),
                         ('1', '1', '1', '1'))

    def test_wholly_unobserved_bounded_window(self):
        summary = self.run_case('2000-01-01T12:00:00Z', '2000-01-01T16:00:00Z')
        self.assertEqual((summary['samples'], summary['coverage']['expected'], summary['coverage']['missing']),
                         (0, 4, 4))
        empty, = self.rows('gaps.csv')
        self.assertEqual((empty['first_missing_utc'][11:13], empty['last_missing_utc'][11:13]),
                         ('12','15'))
        self.assertEqual(self.rows('samples.csv'), [])
        self.assertIsNone(summary['peak_change'])

    def test_coalesced_long_absence(self):
        summary = self.run_case('2001-01-01T00:00:00Z', '2002-01-01T00:00:00Z')
        self.assertEqual((summary['coverage']['missing'], len(self.rows('gaps.csv'))), (8760, 1))
        row, = self.rows('coverage.csv')
        self.assertEqual((row['old_rating'], row['new_rating']), ('',''))

    def test_inferred_window_from_observed_extent(self):
        cov = self.run_case(None, None)['coverage']
        self.assertEqual((cov['anchor_utc'], cov['until_utc'], cov['expected'], cov['missing']),
                         ('2000-01-01T01:00:00Z','2000-01-01T09:00:00Z',8,1))
