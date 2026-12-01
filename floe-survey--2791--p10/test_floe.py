import subprocess
import sys
import unittest

try:
    import floe
except ModuleNotFoundError:
    floe = None


class ExpeditionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(floe, "expedition engine missing")

    def test_certificates_and_optimum(self):
        for seed in [*range(48), 4294967295]:
            lake = floe.generate(seed)
            end = floe.replay(lake, lake.certificate)[-1]
            self.assertEqual(end.status, "landed")
            best = floe.solve(lake)
            self.assertGreaterEqual(best.score, end.score)
            self.assertEqual(floe.replay(lake, best.route)[-1], best)

    def test_reverse_crossing_and_replay_boundaries(self):
        lake = floe.generate(17)
        first = lake.certificate[:2]
        for route in ['', 'A', first+'E', first+'?', lake.certificate+'A']:
            with self.subTest(route=route), self.assertRaises(ValueError):
                floe.replay(lake, route)

    def test_cache_and_end_order(self):
        lake = floe.Lake(0, ('EF','FG','GH','DH','CD','BC','AB','AE','BF'), {'G':4,'D':7}, frozenset('F'), 6, 'EFGHDCBAE')
        steps = floe.replay(lake, lake.certificate)
        self.assertEqual([s.food for s in steps], [6,7,6,5,4,3,2,1,0])
        self.assertEqual(steps[-1].score,11)
        self.assertEqual(floe.replay(lake, 'EABFE')[-1].status,'short')
        loss = floe.replay(floe.Lake(0, ('AE',), {'A':9}, frozenset(), 2,''), 'EA')[-1]
        self.assertEqual((loss.status, loss.score), ('stranded', 0))
        low = floe.Lake(0, ('AE','AB'), {}, frozenset(), 1,'')
        self.assertEqual(floe.replay(low, 'EA')[-1].status, 'empty')

    def test_debrief_compares_returnable_and_dead_end_branches(self):
        lake = floe.generate(9)
        prefix = 'EABC'
        options = floe.alternatives(lake, floe.replay(lake,prefix)[-1])
        self.assertTrue(any(r['destination']=='D' and r['best_score'] is None for r in options))
        self.assertEqual({r['destination']: r['best_score'] for r in options}, {'D': None, 'G': 23})
        cli = subprocess.run([sys.executable, 'floe.py', 'debrief', '9', prefix],
                             check=True, capture_output=True, text=True)
        self.assertIn('无法带足样本回营', cli.stdout)
        self.assertIn('最高 23 分', cli.stdout)
        for option in options:
            if option['best_score'] is not None:
                end=floe.replay(lake,option['witness'])[-1]
                self.assertTrue(end.route.startswith(prefix+option['destination']))
                self.assertEqual((end.status,end.score),('landed',option['best_score']))
        self.assertEqual(floe.alternatives(lake,floe.replay(lake,'EABCGFE')[-1]),[])

    def test_invalid_seed(self):
        for value in [-1, 2**32, True, 'a']:
            with self.assertRaises(ValueError):
                floe.generate(value)

    def test_cli_replay_and_invalid_input(self):
        args = [sys.executable, 'floe.py', 'replay','17']
        win = subprocess.run(args+[floe.generate(17).certificate], capture_output=True, text=True)
        self.assertEqual(win.returncode,0)
        self.assertIn('回营成功', win.stdout)
        err = subprocess.run(args+['E?'], capture_output=True, text=True)
        self.assertEqual(err.returncode,2)
        self.assertNotIn('Traceback', err.stderr)
