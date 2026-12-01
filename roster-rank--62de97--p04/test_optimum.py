import itertools
import unittest

from optimum import optimize
from roster import oracle, stats


class TestFlow(unittest.TestCase):
    def test_both_objectives_against_all_assignments(self):
        lists = [[],["a"],["b"],["a","b"],["b","a"]]
        for capacities in itertools.product(range(3),repeat=2):
            for choices in itertools.product(lists,repeat=3):
                graph={"capacity":dict(zip("ab",capacities)),"preferences":dict(zip("123",choices))}
                metrics=stats(graph,optimize(graph))
                self.assertEqual((metrics["matched"],metrics["first"]),oracle(graph))

    def test_forced_chain(self):
        g={"capacity":dict.fromkeys("abcde",1),
           "preferences":dict(zip("12345",[list(v) for v in ("ab","bc","cd","de","a")]))}
        self.assertEqual(optimize(g),dict(zip("12345","bcdea")))
