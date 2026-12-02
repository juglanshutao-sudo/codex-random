import unittest
import numpy as np
from gap_atlas import Config, run_sweep, crossings


class SweepTests(unittest.TestCase):
    def test_first_and_repeated_downcrossings(self):
        self.assertEqual(crossings(np.array([.4,-.1,.2,0.]),[0,.1,.2,.3]), [[0,.1],[.2,.3]])
        self.assertEqual(crossings(np.array([.4,.3]),[0,.1]), [])

    def test_grid_pairing_and_seed_replay(self):
        cfg = Config(seed=617, trials=4, points=31, bootstrap=24)
        levels = [0,.005,.05]
        rows, summary = run_sweep(cfg,levels)
        self.assertEqual(len(rows),4*2*3)
        for trial in range(cfg.trials):
            group = [r for r in rows if r['trial']==trial]
            self.assertEqual(len({r['held_out'] for r in group}),1)
            for pattern in ['iid','burst']:
                self.assertEqual(len({r['max_bracket'] for r in group if r['pattern']==pattern}),1)
        self.assertEqual(summary,run_sweep(cfg,levels)[1])
        self.assertEqual(len(summary['patterns']['burst']['points']),3)
        self.assertLessEqual(summary['patterns']['iid']['bootstrap_crossings'],24)
        for levels in [[0,0], [0,float('inf')], [.05,0], [.01,.02]]:
            with self.assertRaisesRegex(ValueError,'noise'):
                run_sweep(cfg,levels)
