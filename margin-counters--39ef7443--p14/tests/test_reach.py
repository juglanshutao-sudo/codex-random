import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from board import Board, RuleError, replay, MAX_STEPS
from reach import search

ROOT=Path(__file__).resolve().parents[1]


class ReachTest(unittest.TestCase):
    def test_public_runs(self):
        path=ROOT/'examples'/'reach'
        for stem,src,who,w,budget in (
            ('possible','seven/exchange','o0.1',32,64),
            ('limited','seven/exchange','o0.1',32,1),
            ('impossible','19x13-start','o0.0',32,64)):
            opening=replay(json.loads((ROOT/'examples'/f'{src}.json').read_text()))
            result=search(opening,who,w,budget)
            self.assertEqual(result,json.loads((path/f'{stem}.json').read_text()))
        self.assertEqual(json.loads((path/'witness.json').read_text()),json.loads((path/'possible.json').read_text())['witness'])

    def test_nontermination_boundary_and_saved_prefix(self):
        board=Board(7,7,4)
        limited = search(board,'o0.1',32,4)
        self.assertEqual(limited['status'],'budget_exhausted')
        self.assertEqual(limited['destinations_seen'],[16])
        self.assertFalse(limited['all_destinations_known'])
        self.assertIsNone(limited['witness'])
        result=search(board,'o0.1',32,5)
        self.assertEqual(result['status'],'reachable')
        self.assertEqual(board.steps,[])

    def test_already_settled_or_original_buried(self):
        board=Board(7,7,4)
        board.finish(seed=3)
        group=next(t for t in board.live if 'o0.1' in board.children(t))
        value=1 << sum(board.live[group])
        result=search(board,'o0.1',value)
        self.assertEqual(group,result['final_counter'])
        self.assertEqual(result['witness'],board.record())
        self.assertEqual(search(board,'o0.1',1)['destinations_seen'],[value])

    def test_overflow_and_invalid_queries(self):
        board=Board(7,7,3)
        self.assertEqual(search(board,'o0.1',16)['reason'],'no_canonical_finish_on_this_board')
        for origin,target,budget in (('m1',16,3),('o0.0',3,1),('o0.0',1,0),('o0.0',True,1)):
            with self.assertRaises(RuleError):
                search(board,origin,target,budget)

    def test_full_transcript_ceiling_is_separate(self):
        board=Board(3,3,3)
        for _ in range(MAX_STEPS//2):
            board.apply({'slide':'o0.1','to':[1,0]})
            board.apply({'slide':'o0.1','to':[0,1]})
        result=search(board,'o0.0',1)
        self.assertEqual(result['status'],'witness_limit')
        self.assertIsNone(result['witness'])
        self.assertGreater(result['constructed_path_steps'],MAX_STEPS)

    def test_cli_negative_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'w.json'
            dest.write_text('prior')
            cmd=[sys.executable,str(ROOT/'counters.py'),'reach',str(ROOT/'examples/19x13-start.json'),'o0.0','32','--witness-only','-o',str(dest)]
            proc=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertIn('unreachable',proc.stderr)
            self.assertEqual(dest.read_text(),'prior')
