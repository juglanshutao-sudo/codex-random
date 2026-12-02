import itertools
import unittest
from roster import run, replay, oracle, compare, check_graph, stats


class TestAssignment(unittest.TestCase):
    def test_all_three_people_two_slots(self):
        lists=[[],["x"],["y"],["x","y"],["y","x"]]
        for caps in ((0,0),(0,1),(1,1),(2,1)):
            for preferences in itertools.product(lists,repeat=3):
                g={"capacity":dict(zip("xy",caps)), "preferences":dict(zip("ABC",preferences))}
                n,first=oracle(g)
                for order in itertools.permutations("ABC"):
                    m,trace=run(g,order,True)
                    self.assertEqual(replay(g,order,trace),m)
                    self.assertEqual(len(m),n)
                    self.assertLessEqual(stats(g,m)["first"],first)
    def test_empty(self):
        g={"preferences":{},"capacity":{}}
        self.assertEqual(compare(g,[])["serial"]["assignment"],{})
    def test_invalid(self):
        for choices,cap in [(["a","a"],1),(["z"],1),([],True),([], -1)]:
            with self.assertRaises(ValueError):
                check_graph({"capacity":{"a":cap},"preferences":{"p":choices}})
    def test_tampering(self):
        g={"preferences":{"x":["a","b"],"y":["a"]},"capacity":{"a":1,"b":1}}
        _,trace=run(g,["x","y"],True)
        self.assertEqual(trace[-1]["moves"],[["x","a","b"],["y",None,"a"]])
        trace[-1]["moves"].pop(0)
        with self.assertRaises(ValueError):
            replay(g,["x","y"],trace)


if __name__=="__main__":
    unittest.main()
