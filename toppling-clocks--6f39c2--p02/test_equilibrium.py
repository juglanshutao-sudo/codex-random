import itertools
import unittest

from sandpile import neighbors, recurrent
from study import validate
from equilibrium import recurrent_board, wired_edges


class EquilibriumChecks(unittest.TestCase):
    def test_burning_bijection_on_every_two_by_two_tree(self):
        edges = wired_edges(2)
        boards = []
        for parent in itertools.product(range(4), repeat=4):
            board = recurrent_board(edges, parent)
            if board is not None:
                boards.append(tuple(board))
        expected = {heights for heights in itertools.product(range(4), repeat=4)
                    if recurrent(heights, neighbors(2))}
        self.assertEqual(len(boards), 192)
        self.assertEqual(set(boards), expected)

    def test_signed_seed_collision(self):
        with self.assertRaises(ValueError):
            validate([7], [-17, 17], 24)
