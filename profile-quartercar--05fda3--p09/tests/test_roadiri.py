import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import interval_travel
from roadiri import analyze

DEMO = ROOT / 'examples'


class GoldenCar(unittest.TestCase):
    def test_flat_and_constant_grade(self):
        x = np.arange(201) / 4
        for z in (np.full(201, 12), 500 + x * 0.012):
            self.assertLess(max(interval_travel(z, 0.25)), 2e-13)

    def test_filtered_slopes_fine_sampling(self):
        x = np.arange(501) / 10
        z = np.sin(x) / 100
        # Direct average of three raw slopes equals a three-spacing difference.
        raw = np.diff(z) / 0.1
        np.testing.assert_allclose(np.convolve(raw, np.ones(3)/3, mode='valid'),
                                   (z[3:] - z[:-3])/0.3, atol=1e-14)
        travel = interval_travel(z, 0.1)
        self.assertTrue(np.isfinite(travel[:-2]).all())
        self.assertTrue(np.isnan(travel[-2:]).all())

    def test_sign_and_scale(self):
        z = np.sin(np.arange(301)/7) * 0.003
        np.testing.assert_allclose(2*interval_travel(z, 0.25), interval_travel(-2*z, 0.25))


class Survey(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.cfg = json.loads((DEMO/'job.json').read_text())
        self.files = [DEMO/'survey-a.csv', DEMO/'survey-b.csv']

    def calculate(self, cfg=None, files=None):
        config = self.base/'config.json'
        config.write_text(json.dumps(self.cfg if cfg is None else cfg))
        return analyze(config, self.files if files is None else files)

    def make_csv(self, name, rows):
        out = self.base/name
        with out.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['distance', 'left', 'right'])
            writer.writerows(rows)
        return out

    def test_reference_segments_in_normal_entry(self):
        data = np.loadtxt(DEMO/'reference/profile_1.txt')
        cfg = {**self.cfg, 'elevation_unit':'m', 'init_m': (80/3.6)*0.5,
               'segment_edges_m': [478,498,518,538], 'exclusions_m':[]}
        file = self.make_csv('profile.csv', [(x, z, '') for x,z in data])
        r, _ = self.calculate(cfg, [file])
        np.testing.assert_allclose([s['left']['iri_m_per_km'] for s in r['sections']],
                                   [3.67078795, 3.94292964, 4.37140394], atol=1e-8, rtol=0)
        self.assertIsNone(r['overall']['paired']['iri_m_per_km'])

    def test_gaps_and_joint_support(self):
        r, (x, travel, status, _) = self.calculate()
        self.assertEqual(r['overall']['eligible_m'], 117.5)
        for side, expected in [('left', 113.5), ('right',109), ('paired',109)]:
            self.assertEqual(r['overall'][side]['covered_m'], expected)
        common = np.isfinite(travel).all(axis=1) & ((x[:-1]<56) | (x[:-1]>=58.5))
        self.assertAlmostEqual(r['overall']['paired']['iri_m_per_km'],
                               travel[common].mean(axis=1).sum()/109*1000)
        self.assertEqual(status[np.where(x==88)[0][0],0], 'acquisition_gap')
        self.assertEqual(len(r['runs']), 5)
        self.assertEqual(r['short_windows']['paired']['peak']['from_m'], 63.5)
        self.assertEqual(r['short_windows']['paired']['complete_windows'], 316)

    def test_state_reset_after_actual_gap(self):
        r, (x, travel, _, _) = self.calculate()
        cfg = {**self.cfg, 'segment_edges_m':[92,120]}
        suffix = []
        with self.files[-1].open() as stream:
            for row in csv.reader(stream):
                if row[0] != 'distance' and float(row[0]) >= 92:
                    suffix.append(row)
        _, (_, independent, _, _) = self.calculate(cfg, [self.make_csv('suffix.csv', suffix)])
        np.testing.assert_array_equal(independent, travel[x[:-1]>=92])

    def test_file_stitch_and_point_provenance(self):
        r, (_, split, _, _) = self.calculate()
        self.assertEqual(r['duplicate_endpoints'], [{'retained':'F1:178','also_in':'F2:2'}])
        lines = self.files[0].read_text().splitlines() + self.files[1].read_text().splitlines()[2:]
        joined = self.base/'whole.csv'
        joined.write_text('\n'.join(lines)+'\n')
        whole, (_, continuous, _, _) = self.calculate(files=[joined])
        np.testing.assert_array_equal(split, continuous)
        self.assertEqual(r['overall']['paired'], whole['overall']['paired'])

    def test_units_and_statistics_do_not_reset(self):
        r, (_, travel, _, _) = self.calculate()
        cfg = copy.deepcopy(self.cfg)
        cfg.update({'distance_unit':'ft','elevation_unit':'in', 'stations':[],
                    'segment_edges_m':[0,23,51.421,120],'exclusions_m':[]})
        paths = []
        for i, path in enumerate(self.files):
            with path.open() as stream:
                rows = list(csv.reader(stream))[1:]
            rows = [[float(d)/0.3048, float(l)/25.4, float(q)/25.4 if q else ''] for d,l,q in rows]
            paths.append(self.make_csv(f'{i}.csv', rows))
        other, (_, converted, _, _) = self.calculate(cfg, paths)
        np.testing.assert_allclose(travel, converted, atol=1e-14, rtol=0)
        self.assertEqual(other['overall']['station_spans'][0]['branch'], None)
        self.assertAlmostEqual(sum(s['paired']['suspension_travel_m'] for s in other['sections']),
                               other['overall']['paired']['suspension_travel_m'])
        span = r['overall']['station_spans'][-1]
        self.assertEqual((span['station_from_m'], span['station_to_m']), (8075,8051))

    def test_short_runs_and_partial_interval_exclusion(self):
        cfg = {**self.cfg,'segment_edges_m':[0,22],'exclusions_m':[[15.04,15.11],[15.09,15.15]]}
        rows = [(i/4, i%3, 1 if i<20 else '') for i in range(89)]
        r, _ = self.calculate(cfg,[self.make_csv('short.csv',rows)])
        self.assertIsNone(r['overall']['paired']['iri_m_per_km'])
        self.assertAlmostEqual(r['overall']['left']['covered_m'], 21.89)
        self.assertEqual(r['unavailable'][0]['reason'], 'short_initialization')
        self.assertEqual(r['short_windows']['paired']['complete_windows'], 0)

    def test_invalid_cli_does_not_create_output(self):
        p = self.base/'out.json'
        run = subprocess.run([sys.executable, str(ROOT/'roadiri.py'), str(DEMO/'job.json'),
                              str(DEMO/'bad-order.csv'), '--output', str(p)], capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn(b'F1:4', run.stderr)
        self.assertFalse(p.exists())

    def test_irregular_samples_refused(self):
        rows = [(0,0,0),(0.27,1,1),(0.52,1,1)]
        cfg = {**self.cfg, 'segment_edges_m':[0,0.52]}
        with self.assertRaisesRegex(ValueError, 'irregular spacing'):
            self.calculate(cfg,[self.make_csv('irregular.csv',rows)])


if __name__ == '__main__':
    unittest.main()
