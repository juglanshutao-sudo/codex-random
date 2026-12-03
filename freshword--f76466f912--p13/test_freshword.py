import copy
import itertools
import random
import unittest

from check import verify
from freshword import compare
from model import FormatError, Machine, pair, run


def fixed_oracle(a, b, palette):
    """Concrete graph traversal with a fixed data domain, no orbit classes."""
    start = (a.start, None, b.start, None)
    frontier, seen, depth = {start}, {start}, 0
    while frontier:
        new = set()
        for p, x, q, y in frontier:
            if (p in a.accept) != (q in b.accept):
                return depth
            for t, d in itertools.product(a.tags, palette):
                pp, xx, *_ = a.step(p, x, t, d)
                qq, yy, *_ = b.step(q, y, t, d)
                new.add((pp,xx,qq,yy))
        frontier = new - seen
        seen.update(frontier)
        depth += 1
    return None


class FreshTests(unittest.TestCase):
    def setUp(self):
        self.left, self.right = pair("examples/left.json","examples/right.json")

    def test_third_atom(self):
        result = compare(self.left,self.right)
        self.assertEqual(result["word"], [["scan",v] for v in "abc"])
        self.assertEqual(verify(self.left,self.right,result)["shortest_length"], 3)
        self.assertIsNone(fixed_oracle(self.left,self.right,"ab"))
        self.assertEqual(fixed_oracle(self.left,self.right,"abc"),3)
        self.assertTrue(run(self.left,[["scan",d] for d in "甲乙丙"])["accept"])

    def test_closed_certificate(self):
        b = Machine.read("examples/renamed.json")
        cert = compare(self.left,b)
        self.assertEqual(verify(self.left,b,cert)["verified"],"equivalent")
        cert["relation"].pop()
        with self.assertRaises(FormatError):
            verify(self.left,b,cert)

    def test_witness_tamper(self):
        cert = compare(self.left,self.right)
        cert["word"][2][1] = "a"
        with self.assertRaises(FormatError):
            verify(self.left,self.right,cert)

    def test_empty_and_nonminimal(self):
        right = copy.deepcopy(self.left)
        right.accept |= {right.start}
        self.assertEqual(compare(self.left,right)["word"],[])
        verify(self.left,right,compare(self.left,right))
        right.accept = frozenset(right.states)
        cert = {"format":"freshword/1","result":"different","word":[["scan","a"]]}
        with self.assertRaisesRegex(FormatError,"shorter"):
            verify(self.left,right,cert)

    def test_seeded_differential(self):
        rng = random.Random(76413)
        def make():
            states = {}
            for s in ("0","1","2"):
                states[s] = {tag:{g:[rng.choice(["0","1","2"]),rng.choice(["store","keep","clear"])]
                                  for g in ("same","other")} for tag in ("close","open")}
            return Machine(("close","open"),"0",frozenset(s for s in states if rng.randrange(2)),states)
        for n in range(120):
            a, b = make(), make()
            if n % 4 == 0:
                b = copy.deepcopy(a)
            cert = compare(a,b)
            verified = verify(a,b,cert)
            self.assertEqual(verified.get("shortest_length"),fixed_oracle(a,b,"abc"))


if __name__ == "__main__":
    unittest.main()
