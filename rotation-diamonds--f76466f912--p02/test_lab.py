import itertools
import json
import unittest

from engine import explore, intervene, replay, validate
from lab import EXAMPLE, checked, compare, sweep


class LatticeTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(EXAMPLE.read_text())

    def test_diamond_and_chain(self):
        base = checked(self.case)
        changed = intervene(self.case,"left",0,1)
        chain = checked(changed)
        effect = compare(self.case,changed,base,chain)
        self.assertEqual((base["paths"],chain["paths"]),(2,1))
        self.assertEqual(len(effect["retained"]),2)
        self.assertEqual(effect["removed"],{"1032":[(0,0)]})
        a,b = base["diamonds"][0]["first"]
        self.assertEqual(replay(base,[a,b])[-1],replay(base,[b,a])[-1])
        first, second = chain["precedes"][0]
        self.assertEqual(replay(chain,[first,second]),["3012","3210","1230"])
        with self.assertRaises(ValueError):
            replay(chain,[second])

    def test_all_size_two_profiles(self):
        rows = list(itertools.permutations(range(2)))
        for profile in itertools.product(rows, repeat=4):
            left, right = profile[:2], profile[2:]
            checked({"left":list(map(list,left)),"right":list(map(list,right))})

    def test_singleton_and_invalid(self):
        self.assertEqual(checked({"left":[[0]],"right":[[0]]})["paths"],1)
        for wrong in (None, {}, {"left":[],"right":[]},{"left":[[True]],"right":[[0]]},
                      {"left":[[1,1],[0,1]],"right":[[0,1],[0,1]]}):
            with self.assertRaises(ValueError):
                validate(wrong)
        for side,person,pos in (("left",0,-1),("left",0,3),("left",4,0),("x",1,1)):
            with self.assertRaises(ValueError):
                intervene(self.case,side,person,pos)

    def test_neighborhood_and_mismatched_covers(self):
        from oracle import verify
        self.assertEqual(len(sweep(self.case)),24)
        graph = explore(self.case)
        graph["edges"].pop()
        with self.assertRaises(RuntimeError):
            verify(self.case,graph)


if __name__ == "__main__":
    unittest.main()
