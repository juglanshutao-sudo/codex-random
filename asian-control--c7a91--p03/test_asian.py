import math
import unittest
from statistics import NormalDist

import numpy as np


class AsianTests(unittest.TestCase):
    def setUp(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec("asian"), "pricing engine required")
        import asian
        self.engine = asian

    def test_single_fixing_is_european_call(self):
        e = self.engine
        c = e.Contract(fixings=1)
        d1 = (math.log(c.spot / c.strike) + (c.rate + c.vol ** 2 / 2) * c.years) / (c.vol * math.sqrt(c.years))
        d2 = d1 - c.vol * math.sqrt(c.years)
        expected = c.spot * NormalDist().cdf(d1) - c.strike * math.exp(-c.rate*c.years) * NormalDist().cdf(d2)
        self.assertAlmostEqual(e.geometric_price(c), expected, places=11)
        a, g = e.payoffs(c, np.array([[-1.0], [1.0]]))
        np.testing.assert_allclose(a, g, atol=1e-12)

    def test_no_initial_fixing_and_arithmetic_dominance(self):
        e = self.engine
        c = e.Contract(spot=80, strike=60, vol=0, fixings=3, rate=.12)
        prices = 80 * np.exp(np.array([.04, .08, .12]))
        a, g = e.payoffs(c, np.zeros((1, 3)))
        np.testing.assert_allclose(a, math.exp(-.12)*(np.mean(prices)-60))
        np.testing.assert_allclose(g, math.exp(-.12)*(np.prod(prices)**(1/3)-60))
        self.assertAlmostEqual(e.geometric_price(c), g[0], places=11)
        self.assertGreater(a[0], g[0])

    def test_independent_fit_and_zero_pilot(self):
        e = self.engine
        a = np.array([3., 5., 20., 40.])
        g = np.array([1., 2., 5., 6.])
        self.assertEqual(e.estimate(a,g,2,3), (25., 2., False))
        self.assertEqual(e.estimate(a,np.array([1.,1.,5.,6.]),2,3), (30., 0., True))

    def test_validation(self):
        e = self.engine
        for kwargs in (dict(vol=-1),dict(spot=0),dict(rate=float('nan')),dict(fixings=0)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                e.Contract(**kwargs)
        with self.assertRaises(ValueError):
            e.estimate(np.zeros(4), np.zeros(4), 4, 0)

class StudyTests(unittest.TestCase):
    def test_report_from_run(self):
        import json
        import pathlib
        import subprocess
        import sys
        import tempfile
        import csv
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / 'results'
            args = [sys.executable, '-B', 'study.py', '--out', str(dest), '--replicates','12',
                    '--paths','96','--pilot','8','--reference-batches','8','--reference-paths','100',
                    '--bootstrap','100']
            proc = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            summary = json.loads((dest/'summary.json').read_text())
            self.assertEqual(summary['analysis'], 'exploratory')
            self.assertEqual(len(summary['scenarios']),5)
            with (dest/'trials.csv').open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows),60)
            self.assertEqual(rows[0]['production_paths'],'88')
            self.assertTrue((dest/'diagnostic.png').stat().st_size>1000)
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertEqual(len(rows),60)

    def test_reference_has_correct_cash_flow(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec("study"), "independent benchmark required")
        from asian import Contract
        from study import reference_batch
        c = Contract(strike=80, vol=0, fixings=2)
        actual = reference_batch(c,100,np.random.default_rng(3))
        expected = math.exp(-.03)*(50*(math.exp(.015)+math.exp(.03))-80)
        self.assertAlmostEqual(actual,expected,places=11)
