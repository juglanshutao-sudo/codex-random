"""Independent normal-play oracle: immutable edge sets, union-find, no values."""
from fractions import Fraction
from functools import cache
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path
import copy
import unittest

from dyadic import make_word, simplest, stalk_value
from grove import Board, Edge, balance, compose, plant
from play import Match, read_json, write_json


def outcome(board, side):
    @cache
    def win(edges, turn):
        for move in edges:
            if move.color != turn:
                continue
            parent = {}

            def root(v):
                while v in parent:
                    v = parent[v]
                return v

            remaining = edges - {move}
            for e in remaining:
                a, b = root(e.u), root(e.v)
                if a != b:
                    parent[a] = b
            supported = frozenset(e for e in remaining if root(e.u) == root(board.ground))
            if not win(supported, 'R' if turn == 'B' else 'B'):
                return True
        return False

    return win(frozenset(board.edges), side)


class Checks(unittest.TestCase):
    def check_outcome(self, board):
        value = board.value(board.full)
        for side in ('B', 'R'):
            self.assertEqual(outcome(board, side), value > 0 if side == 'B' else value < 0,
                             (side, board.dump()))

    def test_all_stalk_pairs(self):
        words = [''.join(chars) for n in range(5) for chars in product('BR', repeat=n)]
        for a, b in product(words, repeat=2):
            board = compose((plant(a), plant(b)))
            self.check_outcome(board)
            self.assertEqual(board.value(board.full), stalk_value(a) + stalk_value(b))
        print(f'{len(words)**2} ordered stalk pairs; 1922 starting-side comparisons')

    def test_shared_support_and_loops(self):
        topology = [('g','a'), ('g','b'), ('a','t'), ('b','t'), ('t','y'), ('t','t')]
        for colors in product('BR', repeat=len(topology)):
            edges = [Edge(str(i), u, v, colors[i]) for i, (u, v) in enumerate(topology)]
            self.check_outcome(Board('g', edges))
        print('64 colorings of two-path canopy with a loop; 128 starting-side comparisons')
        board = Board.read(read_json('examples/paired-support.grove'))
        match = Match(board)
        self.assertEqual(match.play('west')['fell'], [])
        self.assertEqual(match.play('east')['fell'], ['crown'])

    def test_inverse_balance_long(self):
        for den in (1, 2, 4, 8, 16, 32, 64):
            for num in range(-65, 66):
                v = Fraction(num, den)
                self.assertEqual(stalk_value(make_word(v)), v)
        board = plant('BR' + 'R' * 126)
        self.assertEqual(board.value(board.full), Fraction(1, 2**127))
        self.assertEqual(make_word(Fraction(1, 2**127)), 'B' + 'R' * 127)
        a, b = plant('BRB'), plant('RB')
        out, note = balance(a, b)
        self.assertEqual(note['correction'], '-5/4')
        self.assertEqual(out.value(out.full), b.value(b.full))
        out, note = balance(a, a)
        self.assertEqual(note['ground_up'], '')
        self.assertEqual(len(out.edges), 3)

    def test_sessions(self):
        board = Board.read(read_json('examples/half-step.grove'))
        for start in 'BR':
            g = Match(board, start)
            while g.legal():
                g.play(board.edges[g.best()].id)
            self.assertEqual(g.side, 'R')
            restored = Match.restore(g.save())
            self.assertEqual(restored.mask, g.mask)
            tampered = copy.deepcopy(g.save())
            tampered['moves'][0]['after'] = '999'
            with self.assertRaisesRegex(ValueError, 'verification'):
                Match.restore(tampered)
            restored.undo()
            self.assertTrue(restored.legal())
        blank = plant('')
        for first in 'BR':
            self.assertFalse(Match(blank, first).legal())
        for stem in ('BRB','RB'):
            self.check_outcome(plant(stem))
        with TemporaryDirectory() as d:
            p = Path(d) / 'test.match'
            write_json(p, g.save())
            self.assertEqual(Match.restore(read_json(p)).save(), g.save())

    def test_rejections(self):
        for v in ('1/3', '129', '1/' + str(2**128)):
            with self.assertRaises(ValueError):
                make_word(Fraction(v))
        for edges in ([Edge('x','u','v','R')], [Edge('x','g','a','G')],
                      [Edge('x','g','a','B')]*2, [Edge(str(i),'g','a','B') for i in range(13)]):
            with self.assertRaises(ValueError):
                Board('g',edges)
        for sides, v in [((None, None), 0), ((None, -3), -4), ((-4,-2),-3),
                         ((Fraction(-1,2), Fraction(-1,4)), Fraction(-3,8)),
                         ((0,None),1), ((None, Fraction(1,2)),0)]:
            self.assertEqual(simplest(*sides), v)


if __name__ == '__main__':
    unittest.main(verbosity=2)
