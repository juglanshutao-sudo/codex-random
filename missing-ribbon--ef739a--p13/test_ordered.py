import unittest
from itertools import product
from ordered import first
from study import oracle


class OrderedTests(unittest.TestCase):
    def test_every_small_order(self):
        for alphabet, cap in (("ba", 8), ("cba", 5)):
            for n in range(cap + 1):
                for symbols in product(alphabet, repeat=n):
                    stream = "".join(symbols)
                    index, missing = oracle(alphabet, stream)
                    c = first(dict(alphabet=alphabet, stream=stream))
                    self.assertEqual((c["index"], "".join(c["absent"])), (index, missing[0]))

    def test_explicit_token_order(self):
        # Include ties whose domain order differs from Python string sorting.
        a, b = "🙂", "👍🏾"
        c = first({"alphabet":[a,b], "stream":[a,b]})
        self.assertEqual(c["absent"], [a,a])
        self.assertEqual(c["greedy_positions"], [0,None])
