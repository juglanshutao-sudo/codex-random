import itertools
import random
import unittest

from breakwater import optimize
from frontier import frontier


class FrontierTests(unittest.TestCase):
    def test_every_efficient_outcome(self):
        rng = random.Random(2811)
        for _ in range(80):
            n = rng.randrange(1, 10)
            lengths = [rng.randrange(1, 8) for _ in range(n)]
            width = rng.randrange(7, 20)
            old = set(rng.sample(range(1, n), rng.randrange(n)))
            pairs = set()
            for mask in itertools.product((0, 1), repeat=n-1):
                cuts = tuple(i for i, bit in enumerate(mask, 1) if bit)
                bounds = (0, *cuts, n)
                used = [sum(lengths[a:b])+b-a-1 for a, b in zip(bounds, bounds[1:])]
                if max(used) <= width:
                    pairs.add((sum((width-x)**2 for x in used[:-1]), len(old ^ set(cuts))))
            efficient = {(a,b) for a,b in pairs if not any(
                u <= a and v <= b and (u,v) != (a,b) for u,v in pairs)}
            found = list(frontier(lengths, width, old))
            self.assertEqual({(a,b) for a,b,_ in found}, efficient)
            best = optimize(lengths, width, old, quality_first=True)
            self.assertEqual(len(old ^ set(best)), min(pairs)[1])
            for quality, churn, cuts in found:
                bounds = (0, *cuts, n)
                used = [sum(lengths[a:b])+b-a-1 for a,b in zip(bounds, bounds[1:])]
                self.assertLessEqual(max(used), width)
                self.assertEqual(quality, sum((width-x)**2 for x in used[:-1]))
                self.assertEqual(churn, len(old ^ set(cuts)))


if __name__ == "__main__":
    unittest.main()
