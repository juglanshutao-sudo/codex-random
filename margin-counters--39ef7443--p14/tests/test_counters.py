import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from board import Board, RuleError, replay
from oracle import read
from paper import board_sheet, counter_sheet

ROOT = Path(__file__).resolve().parents[1]


class CounterTest(unittest.TestCase):
    def test_two_historical_examples_and_witnesses(self):
        for a,b,n in ((19,13,5),(1206,604,11)):
            game = Board(a,b,n)
            game.finish()
            read(game.record())
            self.assertEqual(replay(game.record()).value(), a*b)
            for id_,cell in game.live.items():
                weight = sum(2**sum(game.origins[t]) for t in game.children(id_))
                self.assertEqual(weight, 2**sum(cell))

    def test_equal_margin_different_histories(self):
        left,right = (replay(json.loads((ROOT/'examples'/f'19x13-{mode}.json').read_text()))
                      for mode in ('first','last'))
        self.assertEqual(set(left.live.values()), set(right.live.values()))
        self.assertNotEqual(left.origin_witness()[5], right.origin_witness()[5])
        self.assertNotEqual(left.steps,right.steps)

    def test_random_manual_opening_then_resume(self):
        for seed in range(32):
            game = Board(15,13,5)
            rng = random.Random(seed)
            for _ in range(24):
                options = list(game.moves())
                if options:
                    game.apply(rng.choice(options))
            game = replay(game.record())
            game.finish(seed=seed)
            read(game.record())

    def test_overflow_retry_keeps_both(self):
        game = Board(3,3,2)
        game.finish()
        self.assertEqual(read(game.record()), ('overflow', [1,0,2]))
        original = game.record()
        with self.assertRaises(RuleError):
            game.apply({'carry': game.buckets()[1,1], 'to':[2,1]})
        game.finish()
        self.assertEqual(original,game.record())

    def test_forgery_reports_first_failing_step(self):
        g = Board(7,7,4)
        g.apply({'slide':'o0.1', 'to':[1,0]})
        g.apply({'carry':['o0.1','o1.0'],'to':[2,0]})
        source = g.record()
        for step in (
            {'slide':'o0.2','to':[2,0]},             # same value, skips a cell
            {'slide':'o1.0','to':[0,1]},             # previously consumed
            {'carry':['o2.0','o2.0'],'to':[3,0]},    # same chip twice
            {'carry':['m1','o2.0'],'to':[4,0]},      # beyond board
            {'carry':['m1','o1.1'],'to':[3,0]},      # same weight, different cells
            {'carry':['m1','o2.0'],'to':[3,1]},      # skipped exponent
        ):
            r = copy.deepcopy(source)
            r['steps'].append(step)
            with self.assertRaisesRegex(RuleError, 'step 3'):
                replay(r)
        with self.assertRaisesRegex(RuleError, 'after step 1'):
            replay({**source, 'steps':source['steps'][:-1]})

    def test_invalid_scalar_types_and_shape(self):
        for args in ((True,1,1),(4,1,2),(-1,2,3),(2,2,0),(2,2,True)):
            with self.assertRaises(RuleError):
                Board(*args)
        game = Board(1,1,1)
        bad = game.record()
        bad['claim']['value'] = True
        with self.assertRaises(RuleError):
            replay(bad)
        with self.assertRaises(RuleError):
            game.apply({'slide': 'o0.0','to':[False,0]})

    def test_zero_and_max_inputs(self):
        for a,b,n in ((0,0,1),(0,255,8),(1,1,1),((1<<24)-1,(1<<24)-1,25)):
            game = Board(a,b,n)
            game.finish()
            read(game.record())

    def test_partial_replay_validates_suffix(self):
        game = Board(7,7,4)
        game.finish()
        self.assertEqual(replay(game.record(), 0).steps, [])
        bad = game.record()
        bad['steps'][-1] = {'slide':'bogus', 'to':[0,0]}
        with self.assertRaisesRegex(RuleError, 'missing or spent'):
            replay(bad, 0)

    def test_cli_share_change_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            start = Path(tmp)/'start.json'
            new = Path(tmp)/'next.json'
            def run(*args, expect=0):
                p = subprocess.run([sys.executable, str(ROOT/'counters.py'), *map(str,args)], capture_output=True, text=True)
                self.assertEqual(p.returncode,expect, p.stderr)
                return p
            run('start',7,7,'--side',4,'-o',start)
            run('slide',start,'o0.1',1,0,'-o',new)
            run('carry',new,'o0.1','o1.0',2,0,'-o',new)
            saved = new.read_bytes()
            run('slide',new,'o0.1',0,1,'-o',new,expect=2)
            self.assertEqual(new.read_bytes(),saved)
            run('finish',new,'--seed',21,'-o',new)
            self.assertIn('canonical',run('verify',new,'--complete').stdout)
            self.assertIn('m1',run('tree',new,'m1').stdout)
            run('fork',new,'--at',2,'-o',new)
            self.assertEqual(new.read_bytes(),saved)
            run('card',new,tmp)
            self.assertTrue((Path(tmp)/'board.svg').is_file())
            run('verify',new,'--complete',expect=2)

    def test_sheet_handles_full_eight_and_empty(self):
        for a in (0,255):
            g = Board(a,a,8)
            self.assertIn('右下角',board_sheet(g))
            self.assertEqual(counter_sheet(g).count('stroke-dasharray="4 3"'),len(g.live))


if __name__ == '__main__':
    unittest.main()
