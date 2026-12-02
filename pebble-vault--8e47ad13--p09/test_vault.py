import json
import unittest
from vault import Board, LEVELS, ROOT, replay_certificate


class VaultTests(unittest.TestCase):
    def test_bundled(self):
        for level, length in zip(LEVELS.values(), (5, 9, 9, 17)):
            board = Board(level, level['cap'])
            cert = json.loads((ROOT/'proofs'/(level['id']+'.json')).read_text())
            self.assertEqual(len(board.solve()), length)
            self.assertEqual(len(replay_certificate(cert)), length)
            self.assertTrue(all(len(s) <= board.capacity for s in cert['states']))

    def test_finished_only(self):
        board = Board(LEVELS['01'], 3)
        with self.assertRaisesRegex(ValueError, 'goal not reached'): board.replay(['+A'])
        with self.assertRaisesRegex(ValueError, 'already complete'): board.replay(board.solve()+['-D'])

    def test_illegal_moves(self):
        board = Board(LEVELS['02'], 3)
        for state, move, reason in [(0,'+', 'invalid'),(0,'+Z','invalid'),(0,'-A','empty'),
                                    (1,'+A','occupied'),(0,'+C','predecessor'),(7,'+D','full')]:
            with self.assertRaisesRegex(ValueError, reason): board.apply(state,move)

    def test_capacity(self):
        level=LEVELS['03']
        for cap in (0,1,2):
            self.assertIsNone(Board(level,cap).solve())
        self.assertEqual(len(Board(level,4).solve()),6)
        for cap in (-1,6):
            with self.assertRaises(ValueError): Board(level,cap)

    def test_forgery(self):
        proof=json.loads((ROOT/'proofs/04.json').read_text())
        proof['states'][1]='A'
        with self.assertRaisesRegex(ValueError,'states'): replay_certificate(proof)
        for bad in [None,[],{'level':'01','capacity':True},{'level':'03','capacity':2,'moves':None}]:
            with self.assertRaises(ValueError): replay_certificate(bad)

    def test_advice_all_reachable(self):
        # A forward search from each reachable state independently checks the
        # distances produced by the reverse multi-source search used for hints.
        for level in LEVELS.values():
            board = Board(level, level['cap'])
            policy = board.advice()
            for state,(remaining,move) in policy.items():
                self.assertEqual(len(board.solve(state)), remaining)
                if move is not None:
                    self.assertEqual(policy[board.apply(state,move)][0],remaining - 1)
                for _, successor in board.neighbors(state):
                    self.assertIn(successor,policy)
