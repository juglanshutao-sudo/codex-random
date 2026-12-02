import itertools
import unittest

from step_budget import solve
from test_step_budget import direct_sse


class RefinementTest(unittest.TestCase):
    def test_neighbour_search_never_worsens_and_leaves_no_improving_single_move(self):
        for seq in itertools.product((0, 1, 3), repeat=5):
            greedy = solve(seq, 3, 'greedy')
            fitted = solve(seq, 3, 'refine')
            self.assertLessEqual(fitted.sse, greedy.sse)
            self.assertEqual(fitted.sse, direct_sse(seq, fitted.ends))
            for first, last in itertools.combinations(range(1, 5), 2):
                ends = (first, last, 5)
                if sum(x != y for x, y in zip(fitted.ends, ends)) <= 1:
                    self.assertGreaterEqual(direct_sse(seq, ends), fitted.sse)
