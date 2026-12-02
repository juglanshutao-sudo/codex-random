import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from gap_atlas import fit, paired_masks, gap_geometry, simulate, summarize, fill_csv, Config


class InterpolationTests(unittest.TestCase):
    def test_irregular_affine_and_bounds(self):
        t = np.array([0., .05, .53, 1.])
        query = np.array([-.1, .37, .71, 1.1])
        for predicted in fit(t, 2 * t - 1, query):
            np.testing.assert_allclose(predicted[1:3], 2 * query[1:3] - 1)
            self.assertTrue(np.isnan(predicted[[0, 3]]).all())

    def test_knots_and_monotonicity(self):
        t = np.array([0., .03, .14, .6, .82, 1.])
        values = np.array([1., 1., 2., 4., 4., 9.])
        for predicted in fit(t, values, t):
            np.testing.assert_allclose(predicted, values)
        q = np.linspace(0, 1, 501)
        for predicted in fit(t, values, q):
            self.assertTrue(np.all(np.diff(predicted) >= -1e-12))

    def test_masks_preserve_budget_and_endpoints(self):
        for length in [5, 31, 121]:
            for rate in [.05, .5, .99]:
                for seed in range(10):
                    iid, burst = paired_masks(length, rate, 6, np.random.default_rng(seed))
                    self.assertEqual(iid.sum(), burst.sum())
                    self.assertGreater(iid.sum(), 0)
                    for mask in (iid, burst):
                        self.assertFalse(mask[0] or mask[-1])
                    runs, longest, spans = gap_geometry(np.arange(length), burst)
                    self.assertEqual(runs, min((iid.sum()+5)//6, length - 2 - iid.sum()+1))
                    self.assertEqual(len(spans), iid.sum())
                    self.assertEqual(max(spans), longest + 1)

    def test_score_schema_and_replay(self):
        cfg = Config(seed=16, trials=4, points=31)
        records = simulate(cfg)
        self.assertEqual(records, simulate(cfg))
        self.assertEqual(len(records), 4 * 4 * 2 * 2)
        summary = summarize(records, cfg)
        self.assertEqual(len(summary['groups']), 16)
        self.assertIsNone(summary['primary']['supported'])
        self.assertEqual(sum(r['held_out'] for r in records if r['pattern']=='iid'),
                         sum(r['held_out'] for r in records if r['pattern']=='burst'))

    def test_csv_originals_and_boundaries(self):
        with tempfile.TemporaryDirectory() as td:
            src, dst = Path(td)/'in.csv', Path(td)/'out.csv'
            src.write_text('time,value,tag\n0,,a\n1,1.00,b\n2,,c\n4,7,d\n5,,e\n')
            fill_csv(src, dst)
            with dst.open() as data:
                rows = list(csv.DictReader(data))
            self.assertEqual([r['status'] for r in rows], ['unbracketed','observed','filled','observed','unbracketed'])
            self.assertEqual([r['value'] for r in rows], ['', '1.00', '', '7', ''])
            self.assertEqual(rows[2]['tag'], 'c')
            self.assertAlmostEqual(float(rows[2]['pchip']), 3.)
            self.assertEqual(rows[-1]['linear'], '')
            src.write_text('time,value\n0,1\n0,4\n')
            with self.assertRaisesRegex(ValueError,'increasing'):
                fill_csv(src,dst)
