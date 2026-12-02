"""Independent integer-grid oracle and end-to-end fixtures (standard library only)."""
from collections import Counter
from fractions import Fraction as F
from itertools import accumulate, product
from pathlib import Path
import tempfile
import unittest

from mass_round import analyze, fast_report, load_rows


def grid_oracle(numerators, denominator):
    endpoints = list(accumulate(numerators, initial=0))
    total = endpoints[-1] // denominator
    for shift in range(denominator):
        # Direct point assignment in tick space, including exact ties.
        points = range(shift, denominator * total, denominator)
        yield [sum(a <= p < b for p in points)
               for a, b in zip(endpoints, endpoints[1:])]


class Research(unittest.TestCase):
    def test_grid(self):
        cases = 0
        for nums in product(range(6), repeat=4):
            d = 4
            if sum(nums) % d:
                continue
            qs = [F(n, d) for n in nums]
            rows = [(str(i), "AB"[i % 2], q) for i, q in enumerate(qs)]
            report = analyze(rows, "A", True)
            fast = fast_report(rows, "A")
            for key in fast.keys() - {"method"}:
                self.assertEqual(fast[key], report[key])
            cases += 1
            group_counts = Counter()
            for shift, expected in enumerate(grid_oracle(nums, d)):
                phase = F(shift, d)
                cell, = [c for c in report["cells"] if F(c["left"]) <= phase < F(c["right"])]
                self.assertEqual(cell["allocation"], expected)
                group_counts[sum(expected[::2])] += 1
            systematic = report["systematic"]
            self.assertEqual(systematic["bias"], ["0"] * 4)
            self.assertEqual(systematic["group_distribution"],
                             {str(k):str(F(v,d)) for k,v in group_counts.items()})
            for i, value in enumerate(systematic["adjacent_covariance"]):
                a,b = qs[i] % 1, qs[i+1] % 1
                self.assertEqual(F(value), max(0, a+b-1)-a*b)
            self.assertLessEqual(F(report["largest_remainder"]["sum_squared_error"]),
                                 F(systematic["mean_sum_squared_error"]))
        self.assertEqual(cases, 322)

    def test_census(self):
        rows = load_rows(Path(__file__).parent / "examples/census.json")
        self.assertEqual(analyze(rows, "all")["largest_remainder"]["allocation"], [4,6,2,8])

    def test_order_dependence(self):
        for name, expected in (("alternating", "4"), ("blocked","0")):
            rows = load_rows(Path(__file__).parent / "examples" / (name+".json"))
            self.assertEqual(analyze(rows, "A")["systematic"]["group_variance"], expected)

    def test_tiny_interval(self):
        d = 10**60 + 7
        rows = [("a", "A", F(1,d)), ("b", "B", F(10**80) - F(1,d))]
        self.assertEqual(analyze(rows, "A")["systematic"]["group_distribution"]["1"], str(F(1,d)))

    def test_reader_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"in.json"
            for payload in ['[{"id":"a","group":"x","quota":0,"quota":1}]', "null","[]",'[{"id":"a","group":"x","quota":true}]',
                            '[{"id":"a","group":"x","quota":"1/0"}]',
                            '[{"id":"a","group":"x","quota":0.1}]']:
                path.write_text(payload)
                with self.assertRaises(ValueError):
                    load_rows(path)
