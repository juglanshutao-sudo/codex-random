import unittest
from fractions import Fraction as F
from itertools import permutations, product

from contextlib import redirect_stdout
from io import StringIO

from draw import analyze, display
from mechanism import compare_assignments, cycle_certificate, eating, exchange, parse, random_priority, trade_graph, validate


class DrawTest(unittest.TestCase):
    def test_named_example(self):
        result = analyze(["ABCD", "ABCD", "BACD", "BACD"])
        self.assertEqual(result["RSD"]["matrix"][0], ["5/12", "1/12", "1/4", "1/4"])
        self.assertEqual(result["RSD"]["trade"]["amount"], "1/12")
        self.assertEqual(result["RSD"]["trade"]["cutoff_gains"],
                         [["1/12","0","0","0"], ["0"]*4, ["1/12","0","0","0"], ["0"]*4])
        self.assertEqual(result["events"][0]["exhausted"], "AB")
        self.assertFalse(result["PS"]["violations"])

    def test_printed_rows_match_json_for_all_supported_sizes(self):
        seven = "BGADECF GABCFED EFDACGB CDBEAGF ECFBDGA CGBDAEF DCEFGBA".split()
        for n in range(2, 8):
            letters = "ABCDEFG"[:n]
            rows = ["".join(ch for ch in row if ch in letters) for row in seven[:n]]
            result = analyze(rows)
            with redirect_stdout(StringIO()) as stream:
                display(result)
            lines = stream.getvalue().splitlines()
            for name in ("PS", "RSD"):
                start = next(i for i, line in enumerate(lines) if line.split() == [name, *letters]) + 1
                for i, expected in enumerate(result[name]["matrix"]):
                    self.assertEqual(lines[start+i].split(), [str(i+1), *expected])

    def test_cycle_does_not_mean_ps_dominates(self):
        result = analyze("ABCD ABCD ACBD ACDB".split())
        self.assertTrue(result["RSD"]["trade"])
        comparison = result["comparison"]
        self.assertEqual(comparison["relation"], "incomparable")
        values = [F(x) for r in comparison["ps_minus_rsd_by_cutoff"] for x in r]
        self.assertEqual(sum(x > 0 for x in values), 4)
        self.assertEqual(sum(x < 0 for x in values), 2)

    def test_full_cutoff_relations(self):
        profile = parse(["AB","BA"])
        good, bad = [[1,0],[0,1]], [[0,1],[1,0]]
        self.assertEqual(compare_assignments(profile, good, good)[0], "equal")
        self.assertEqual(compare_assignments(profile, good, bad), ("ps_dominates", [[1,0],[1,0]]))
        self.assertEqual(compare_assignments(profile, bad, good), ("rsd_dominates", [[-1,0],[-1,0]]))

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
