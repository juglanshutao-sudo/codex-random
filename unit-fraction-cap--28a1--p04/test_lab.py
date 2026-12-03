import unittest
from fractions import Fraction
from itertools import combinations

from lab import scan, solve, targets


def enumerate_sums(cap, max_length):
    oracle = {}
    for k in range(1, max_length + 1):
        for ds in combinations(range(2, cap + 1), k):
            value = sum(Fraction(1, d) for d in ds)
            oracle.setdefault(value, ds)
    return oracle


class Experiment(unittest.TestCase):
    def test_small_grid_by_unpruned_enumeration(self):
        for cap in range(2, 13):
            oracle = enumerate_sums(cap, 4)
            for q in targets(24):
                for k in range(1, 5):
                    want = oracle.get(q, ())
                    if len(want) > k:
                        want = ()
                    run = solve(q, cap, k)
                    self.assertEqual(tuple(run["exact"]["ds"]), want, (q, cap, k))
                    for part in (run["greedy"], run["exact"]):
                        for step in part["steps"]:
                            self.assertEqual(Fraction(step["before"]) - Fraction(1, step["d"]),
                                             Fraction(step["after"]))
                    if run["greedy"]["status"] == "found":
                        self.assertTrue(want)
                        self.assertEqual(sum(Fraction(1, d) for d in run["greedy"]["ds"]), q)

    def test_witness(self):
        run = solve(Fraction(5,12), 6, 2)
        self.assertEqual(run["greedy"]["next_d"], 12)
        self.assertEqual(run["exact"]["ds"], [4, 6])
        self.assertEqual(run["exact"]["layers"][0]["outcome"], "exhausted")
        self.assertEqual(solve(Fraction(5,12),12,1)["greedy"]["status"], "K_exhausted")
        self.assertEqual(solve(Fraction(1,6),6,1)["greedy"]["status"], "found")

    def test_domain(self):
        for q, d, k in [(0,6,2), (1,6,2), (Fraction(1,25),6,2), (Fraction(1,2),1,2),
                        (Fraction(1,2),41,2), (Fraction(1,2),6,5)]:
            with self.assertRaises(ValueError):
                solve(Fraction(q), d, k)
        with self.assertRaises(ValueError):
            scan([6,6], 2, 24)

    def test_monotone(self):
        _, rows, flips = scan([6,12,24,40], 4, 24)
        self.assertEqual(len(rows), 4 * 179)
        for f in flips:
            if f["before_size"]:
                self.assertLessEqual(f["after_size"], f["before_size"])
            if f["before_greedy"]:
                self.assertTrue(f["after_greedy"])


if __name__ == "__main__":
    unittest.main()
