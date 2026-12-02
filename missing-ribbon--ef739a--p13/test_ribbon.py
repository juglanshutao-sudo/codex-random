import unittest
from copy import deepcopy
from itertools import product
from ribbon import analyze, verify
from study import oracle


class RibbonTests(unittest.TestCase):
    def test_exhaustive(self):
        for n in range(7):
            for symbols in product("ab", repeat=n):
                data = dict(alphabet="ab", stream="".join(symbols))
                c = analyze(data)
                verify(data, c)
                k, missing = oracle(**data)
                self.assertEqual(k, c["index"])
                self.assertIn("".join(c["absent"]), missing)

    def test_empty_and_unary(self):
        for n in (0, 1, 100):
            data = dict(alphabet=["x"], stream="x"*n)
            c = analyze(data)
            self.assertEqual(c["index"], n)
            self.assertEqual(c["absent"], ["x"]*(n+1))
            verify(data, c)

    def test_tokens_and_missing_symbol(self):
        data = dict(alphabet=["if", "else", "end"], stream=["end", "if"])
        c = analyze(data)
        self.assertEqual(c["absent"], ["else"])
        verify(data, c)

    def test_invalid_data(self):
        for data in ([], {}, dict(alphabet="", stream=""), dict(alphabet="aa", stream="a"),
                     dict(alphabet=[True], stream=[]), dict(alphabet="A",stream="a")):
            with self.assertRaises(ValueError):
                analyze(data)

    def test_false_certificates(self):
        data = dict(alphabet="ab", stream="abb")
        good = analyze(data)
        for field, value in (("schema","2"), ("ends",[3]), ("ends",[True]), ("ends",[1]),
                             ("index",True), ("length",3.0), ("absent",["b","b"]),
                             ("absent",[[],{}]), ("greedy_positions",[True,None]),
                             ("greedy_positions",[2,None])):
            bad = deepcopy(good)
            bad[field] = value
            with self.assertRaises(ValueError):
                verify(data, bad)

    def test_other_shortest_witness(self):
        # The verifier accepts another minimal proof given correct earliest positions.
        data = dict(alphabet="ab", stream="ab")
        c = analyze(data)
        c.update(absent=["a","a"], greedy_positions=[0,None])
        verify(data,c)


if __name__ == "__main__":
    unittest.main()
