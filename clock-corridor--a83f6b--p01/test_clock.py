import random
import unittest
from clock_model import exchange, estimate, delays, InconsistentTrace


class OffsetTests(unittest.TestCase):
    def test_identical_worlds(self):
        stamps = [(100, 103, 108, 112), (200, 201, 207, 216)]
        result = estimate(stamps)
        self.assertEqual((result.lower, result.upper), (-4, 1))
        self.assertEqual(result.intersection, -1.5)
        for offset in (-4, 1):
            for row in stamps:
                forward, reverse = delays(row, offset)
                self.assertGreaterEqual(min(forward, reverse), 0)
                self.assertEqual(exchange(row[0], offset, forward, reverse, row[2]-row[1]), row)

    def test_minimum_delay_tie(self):
        result = estimate([(10, 12, 12, 18), (20, 26, 26, 28)])
        self.assertEqual(result.minimum_rtt, -2)

    def test_joint_and_individual_inconsistency(self):
        for rows in ([exchange(i*1000000, 20000*(i>=4), 2000, 2000, 137)
                      for i in range(8)], [(0, 1, 10, 2)]):
            with self.assertRaises(InconsistentTrace):
                estimate(rows)

    def test_integer_oracle(self):
        rng = random.Random(42)
        for _ in range(150):
            rows = [exchange(30*i, rng.randrange(-5, 6), rng.randrange(6),
                             rng.randrange(6), rng.randrange(5)) for i in range(3)]
            possible = []
            for offset in range(-11, 12):
                if all(t1 <= t2-offset <= t3-offset <= t4 for t1,t2,t3,t4 in rows):
                    possible.append(offset)
            if possible:
                result = estimate(rows)
                self.assertEqual((result.lower, result.upper), (min(possible), max(possible)))
            else:
                with self.assertRaises(InconsistentTrace):
                    estimate(rows)
