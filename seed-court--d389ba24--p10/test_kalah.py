import random
import unittest
from kalah import Position, analyses, evaluate, sow

class Rules(unittest.TestCase):
    def test_extra(self):
        result = sow(Position.opening(), 3)
        self.assertTrue(result.bonus)
        self.assertEqual(result.position.seat, 0)
        self.assertEqual(result.position.board[:7], (4,4,0,5,5,5,1))

    def test_skip_and_revisit(self):
        start = Position((14,1,0,0,0,0,0, 1,1,1,1,1,1,0))
        result = sow(start, 1)
        self.assertEqual(result.position.board, (1,3,1,1,1,1,1, 2,2,2,2,2,2,0))

    def test_capture_both_sides(self):
        for seat in (0,1):
            rows = (0,1,0,2,1,0,0), (0,1,0,4,0,1,0)
            board = rows[seat] + rows[1-seat]
            result = sow(Position(board, seat), 2)
            self.assertEqual(result.captured, 5)
            self.assertEqual(result.position.board[7*seat+6], 5)

    def test_sweep_precedes_bonus(self):
        result = sow(Position((0,0,0,0,0,1,0, 2,1,0,0,0,0,0)), 6)
        self.assertEqual(result.sweep, (0,3))
        self.assertFalse(result.bonus)
        self.assertTrue(result.position.done)

    def test_random_games(self):
        rng = random.Random(4368)
        for seeds in range(1,7):
            for _ in range(20):
                pos = Position.opening(seeds)
                for _ in range(1000):
                    old = pos
                    pos = sow(pos, rng.choice(pos.legal())).position
                    self.assertEqual(sum(pos.board), 12*seeds)
                    self.assertTrue(all(n >= 0 for n in pos.board))
                    self.assertTrue(all(pos.board[k]>=old.board[k] for k in (6,13)))
                    if pos.done:
                        break
                self.assertEqual(pos.board[6]+pos.board[13],12*seeds)

    def test_search_against_full_minimax(self):
        def exhaustive(p, d):
            if p.done or d == 0:
                return evaluate(p)
            return (max if p.seat==0 else min)(exhaustive(sow(p,i).position,d-1)
                                               for i in p.legal())
        pos = Position.opening(3)
        for _ in range(10):
            if pos.done:
                break
            lines,_ = analyses(pos, 3)
            for line in lines:
                expected = exhaustive(sow(pos,line.pit).position,2)
                self.assertEqual(line.score, expected if pos.seat==0 else -expected)
            pos = sow(pos, lines[0].pit).position

if __name__ == '__main__':
    unittest.main()
