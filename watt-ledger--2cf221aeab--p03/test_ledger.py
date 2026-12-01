import itertools
import unittest
from fractions import Fraction

from experiment import solve
from ledger import offline, online, prepare, replay
from probe import oracle


class LedgerTests(unittest.TestCase):
    def test_published_frege_example(self):
        scale, rows = prepare([[79, 7, 6, 3, 2, 1]] * 20)
        self.assertEqual(replay(rows, scale, online(rows, scale, True))["totals"], [16, 1, 1, 1, 1, 0])

    def test_bad_input(self):
        for bad in (None, [], [[]], [[0, 0]], [[True]], [[-1, 3]], [[1], [1, 0]], [[1.2]], [[10**9 + 1]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prepare(bad)

    def test_different_denominators(self):
        for seq in itertools.product(([2, 0, 1], [0, 2, 3], [1, 3, 3]), repeat=4):
            runs = solve(list(seq), trace=True)
            self.assertEqual(Fraction(runs["offline"]["peak_Wh"]), oracle(seq))
            for run in runs.values():
                for row, step in zip(seq, run['trace']):
                    self.assertGreater(row[step["award"]], 0)
                    self.assertEqual(sum(step["allocated"]), step["period"])
                    self.assertEqual(sum(map(Fraction, step["signed_errors"])), 0)

    def test_tie_and_error_sign(self):
        runs = solve([[1, 1]] * 4, trace=True)
        self.assertEqual([s["award"] for s in runs["debt"]["trace"]], [0, 1, 0, 1])
        self.assertEqual(runs["hamilton"]["first_worst"]["signed_error"], "2")

    def test_budget_and_invalid_paths(self):
        scale, rows = prepare([[1, 0, 1]] * 3)
        with self.assertRaisesRegex(ValueError, "offline limit"):
            offline(rows, scale, limit=2)
        for path in ([0], [0, 1, 2], [-1, 0, 2]):
            with self.assertRaises(ValueError):
                replay(rows, scale, path)


if __name__ == "__main__":
    unittest.main()
