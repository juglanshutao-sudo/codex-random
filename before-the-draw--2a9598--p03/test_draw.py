import unittest
from fractions import Fraction as F
from itertools import permutations, product

from draw import analyze
from mechanism import cycle_certificate, eating, exchange, parse, random_priority, trade_graph, validate


class DrawTest(unittest.TestCase):
    def test_named_example(self):
        result = analyze(["ABCD", "ABCD", "BACD", "BACD"])
        self.assertEqual(result["RSD"]["matrix"][0], ["5/12", "1/12", "1/4", "1/4"])
        self.assertEqual(result["RSD"]["trade"]["amount"], "1/12")
        self.assertEqual(result["RSD"]["trade"]["cutoff_gains"],
                         [["1/12","0","0","0"], ["0"]*4, ["1/12","0","0","0"], ["0"]*4])
        self.assertEqual(result["events"][0]["exhausted"], "AB")
        self.assertFalse(result["PS"]["violations"])

    def test_disjoint_top_pairs(self):
        result = analyze(["ABCD", "ABCD", "CDAB", "CDAB"])
        self.assertEqual(result["RSD"]["matrix"], result["PS"]["matrix"])
        self.assertIsNone(result["RSD"]["trade"])

    def test_symmetry_and_simultaneous_exits(self):
        for n in range(2, 8):
            alphabet = "ABCDEFG"[:n]
            uniform, _ = eating(parse([alphabet] * n))
            self.assertEqual(uniform, [[F(1,n)] * n for _ in range(n)])
            rows = [alphabet[i:]+alphabet[:i] for i in range(n)]
            matrix, events = eating(parse(rows))
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0][-1], list(range(n)))
            self.assertTrue(all(matrix[i][i] == 1 for i in range(n)))

    def test_three_agent_profiles_have_no_rsd_trade(self):
        orders = list(permutations(range(3)))
        for profile in product(orders, repeat=3):
            rsd = random_priority(profile)
            validate(rsd)
            self.assertFalse(cycle_certificate(profile, rsd))
            shares, events = eating(profile)
            validate(shares)
            self.assertEqual(events[-1][1], 1)
            # Directly enumerate all possible topological orders.
            edges = trade_graph(profile, shares)
            self.assertTrue(any(all(r.index(s) < r.index(t) for s in range(3) for t in edges[s])
                                for r in orders))

    def test_invalid_rankings_and_certificate(self):
        for rows in ([], ["AB","AA"], ["ABC","BAC"], ["A"]*8):
            with self.assertRaises(ValueError):
                parse(rows)
        profile = parse(["AB","BA"])
        with self.assertRaises(ValueError):
            exchange(profile, random_priority(profile), [(0,0,1),(1,1,0)])
        with self.assertRaises(ValueError):
            validate([[F(1),0],[F(1),0]])

    def test_renaming_equivariance(self):
        rows = ["ABCD","BACD","DACB","CADB"]
        rename = dict(zip("ABCD","BDAC"))
        other = ["".join(rename[x] for x in row) for row in rows]
        for name in ("PS","RSD"):
            before = analyze(rows)[name]["matrix"]
            after = analyze(other)[name]["matrix"]
            self.assertEqual(before, [[row["ABCD".index(rename[x])] for x in "ABCD"] for row in after])


if __name__ == "__main__":
    unittest.main()
