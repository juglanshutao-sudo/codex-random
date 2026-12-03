"""Exercise the published commands and compare rack solutions to graph outcomes."""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from grove import Board, compose, plant
from play import read_json
from puzzle import Puzzle
from verify import outcome


def run(*args, lines='', ok=True):
    process = subprocess.run([sys.executable, '-B', 'cli.py', *args], input=lines,
                             text=True, capture_output=True)
    if (process.returncode == 0) != ok:
        raise AssertionError((process.returncode, process.stderr))
    return process.stdout + process.stderr


class PuzzleChecks(unittest.TestCase):
    def test_material(self):
        p = Puzzle(read_json('examples/switchback.puzzle'))
        expected = set()
        # Check zero by normal-play outcomes in the full graph, independently of fractions.
        for size in range(1,len(p.rack) + 1):
            for choice in combinations(range(len(p.rack)),size):
                words = [p.rack[i] for i in choice]
                if sum(map(len,words)) > p.budget:
                    continue
                b = compose([plant(w) for w in [p.base, *words]])
                if not outcome(b,'B') and not outcome(b,'R'):
                    expected.add(frozenset(choice))
        self.assertEqual(set(p.solutions), expected)
        self.assertEqual([p.cost(c) for c in p.solutions], [4,5])
        p.choose('e', True)
        self.assertIn('drop E', p.hint())
        with self.assertRaisesRegex(ValueError, 'before sealing'):
            p.board()
        p.choose('e', False)
        p.choose('C', True)
        p.choose('D', True)
        with self.assertRaisesRegex(ValueError,'exceeds'):
            p.choose('B', True)
        board = p.board()
        self.assertEqual(board.value(board.full), 0)
        self.assertEqual(p.selected,{2,3})

    def test_cli_forge_solve_seal_play(self):
        with TemporaryDirectory() as d:
            challenge = str(Path(d)/'trial.puzzle')
            output = str(Path(d)/'solved.grove')
            run('forge',challenge,'--base','R','--target=-1/2','--budget','2','--rack','BR','R')
            original = Path(challenge).read_bytes()
            msg = run('forge',challenge,'--base','R','--target=-1/4','--budget','1','--rack','B',ok=False)
            self.assertIn('no nonempty exact solution',msg)
            self.assertEqual(original,Path(challenge).read_bytes())
            text = run('puzzle',challenge,lines=f'seal {output}\ntake A\nseal {output}\nplay B\nauto\nauto\nquit\nquit\n')
            self.assertIn('before sealing',text)
            self.assertIn('verified -1/2',text)
            self.assertIn('RED wins.',text)
            board = Board.read(read_json(output))
            self.assertEqual(board.value(board.full), Fraction(-1, 2))

    def test_ambiguous_ids_and_discovery(self):
        result = run('play','examples/command-edge.grove',lines='help\nworkshop\ncut auto\nreset B\nauto\nquit\n')
        for expected in ('cut auto  |  cut tip','BLUE cut auto','Fell: tip',
                         'BLUE cut tip','balance BASE REF OUT','puzzle [FILE]','replay SAVE'):
            self.assertIn(expected,result)

    def test_zero_needs_a_real_graft(self):
        with self.assertRaisesRegex(ValueError,'no nonempty'):
            Puzzle({'format':'grove-puzzle/1','base':'','target':'0','budget':1,'rack':['B']})
        p = Puzzle({'format':'grove-puzzle/1','base':'','target':'0','budget':2,'rack':['B','R']})
        self.assertFalse(p.complete())
        p.choose('A', True)
        p.choose('B', True)
        self.assertTrue(p.complete())


if __name__ == '__main__':
    unittest.main(verbosity=2)
