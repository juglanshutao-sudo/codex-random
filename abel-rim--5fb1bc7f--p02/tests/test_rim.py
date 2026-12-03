import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from abel import Inversion, chords, grid, make_shell, noise_vector, resolved

ROOT = Path(__file__).resolve().parents[1]


class GeometryTests(unittest.TestCase):
    def test_disk_and_units(self):
        m = Inversion(32, 3.0, [0, .06, 1.0])
        y = 2*np.sqrt(9-m.rays**2)*2.5
        for lam in m.operators:
            np.testing.assert_allclose(m.solve(y, lam), 2.5, atol=8e-14)

    def test_quadratic_emission_against_line_integral(self):
        _, b = grid(32)
        t = np.linspace(0, 1, 8193)
        x = (t[:-1]+t[1:])/2
        length = np.sqrt(1-b*b)
        expected = 2*(b*b*length + length**3/3)
        np.testing.assert_allclose(chords(t, b) @ (x*x), expected, atol=3e-6)

    def test_penalty_stationarity_and_gain(self):
        model = Inversion(32, 1., [0, .06])
        y = noise_vector(32, 5)
        for lam, B in model.operators.items():
            x = model.solve(y, lam)
            grad = model.a.T@(model.a@x-y) + model.penalties[lam]**2*model.d.T@(model.d@x)
            np.testing.assert_allclose(grad, 0, atol=1e-12)
            np.testing.assert_allclose(B@y, x, atol=1e-12)
            diag = np.diag(B@B.T)
            self.assertAlmostEqual(model.noise_gain(lam), np.sqrt(diag.mean()))

    def test_classifier_and_refinement(self):
        yes = np.array([0.,1,0.8,1,0])
        no = np.array([0.,1,0.81,1,0])
        self.assertTrue(resolved(yes, [1,3]))
        self.assertFalse(resolved(no, [1,3]))
        self.assertFalse(resolved(np.ones(7), [2,4]))
        base = make_shell(32, .65, 4)
        finer = make_shell(32, .65, 4, 64)
        self.assertLess(np.max(np.abs(base.clean-finer.clean))/max(finer.clean), .001)


class CommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/'rim.py'), *map(str, args)],
                              capture_output=True, text=True)

    def test_measured_without_truth_and_invalid_radii(self):
        with tempfile.TemporaryDirectory() as folder:
            sample, out = Path(folder)/'r.csv', Path(folder)/'x.csv'
            _, r = grid(8, 5.)
            sample.write_text('radius,projection\n' + ''.join(f'{b},{2*np.sqrt(25-b*b)}\n' for b in r))
            proc = self.run_cli('invert',sample,out,'--radius',5)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with out.open() as f:
                np.testing.assert_allclose([float(x['density']) for x in csv.DictReader(f)], 1., atol=1e-12)
            sample.write_text(sample.read_text().replace(str(r[0]), '0.0', 1))
            proc = self.run_cli('invert',sample,out,'--radius',5)
            self.assertEqual(proc.returncode, 2)
            self.assertIn('midpoints',proc.stderr)

    def test_checked_in_evidence(self):
        path = ROOT/'evidence/study'
        with gzip.open(path/'trials.csv.gz', 'rt') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 4800)
        self.assertEqual(len({tuple(r[k] for k in ('cells','width','separation','noise','seed','lambda'))
                              for r in rows}), 4800)
        claims = json.loads((path/'hypotheses.json').read_text())
        self.assertTrue(claims['H1']['supported'] and claims['H2']['supported'])
