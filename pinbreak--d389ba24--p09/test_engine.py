import unittest
from functools import cache
from engine import apply, grundy, moves, value

@cache
def oracle(bits):
    targets = []
    for pos in range(bits.bit_length()):
        for block in (1, 3):
            mask = block << pos
            if bits & mask == mask:
                targets.append(oracle(bits ^ mask))
    n = 0
    while n in targets:
        n += 1
    return n


class GameTests(unittest.TestCase):
    def test_mask_oracle(self):
        for bits in range(4096):
            state = format(bits, '012b').translate(str.maketrans('10','X.'))
            self.assertEqual(value(state), oracle(bits))
            for start, count, after in moves(state):
                self.assertEqual(after, value(apply(state, start, count)))

    def test_known_sequence(self):
        self.assertEqual([grundy(n) for n in range(12)], [0,1,2,3,1,4,3,2,1,4,2,6])

    def test_illegal(self):
        for move in [(-1,1), (3,2), (2,2), (1,3), (True,1)]:
            with self.assertRaises(ValueError):
                apply('XX.X', *move)
