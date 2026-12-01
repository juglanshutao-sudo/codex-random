import unittest

from atlas import graph, swap_search
from corpus import witnesses
from depth import minimum_release


class DepthTest(unittest.TestCase):
    def test_known_release(self):
        for case,expected in zip(witnesses(), (None, 2)):
            g=graph(case)
            result=minimum_release(g, swap_search(g).picks)
            self.assertEqual(result["min_release"], expected)
            if expected is not None:
                self.assertEqual(len(result["better"]), 3)
                self.assertEqual(len(result["removed"]), 2)
