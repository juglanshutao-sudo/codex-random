import itertools
import unittest
from necklace import MultisetIndex


class Streaming(unittest.TestCase):
    def test_all_intervals_against_enumeration(self):
        for bag in ("", "A", "BAAB", "CCABB"):
            ix = MultisetIndex(bag)
            ordered = sorted(set(itertools.permutations(bag)))
            self.assertEqual(list(ix.window(0, ix.total)), ordered)
            for lo in range(ix.total + 1):
                for hi in range(lo, ix.total + 1):
                    self.assertEqual(list(ix.window(lo, hi)), ordered[lo:hi])
            with self.assertRaises(ValueError):
                list(ix.window(0, ix.total + 1))
