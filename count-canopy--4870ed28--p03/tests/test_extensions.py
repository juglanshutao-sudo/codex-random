import csv
import itertools
import unittest
from decimal import Decimal
from fractions import Fraction
from io import StringIO

from canopy import expectation
from test_workflow import ROOT, cli


class PrecisionTests(unittest.TestCase):
    def test_near_tie_visible_in_compare_and_curve(self):
        input_path = ROOT / "examples/near_tie.csv"
        for args, index in [(("compare", input_path, "--depth", "51", "--fraction"), 0),
                            (("curve", input_path, "--fraction"), 51)]:
            out = cli(*args)
            self.assertEqual(out.returncode, 0, out.stderr)
            row = list(csv.DictReader(StringIO(out.stdout)))[index]
            self.assertEqual(row["sign_a_b"], "1")
            self.assertEqual(row["exact_delta_fraction"], "1/98913082887808032681188722800")
            self.assertAlmostEqual(float(row["delta_a_b"]), 1.010988e-29, delta=1e-34)

    def test_near_zero_can_be_smaller_than_binary_float(self):
        from run import number
        self.assertLess(Decimal(number(Fraction(-1, 10**500))), 0)
        self.assertEqual(Decimal(number(Fraction(0))), 0)

    def test_sparse_huge_population(self):
        self.assertEqual(expectation((10**9-1, 1), 10**9//2), Fraction(3, 2))

    def test_exact_full_curves(self):
        from canopy import curve
        for counts in itertools.product(range(4), repeat=3):
            actual = list(curve(counts, sum(counts)))
            self.assertEqual(actual, [expectation(counts, m) for m in range(sum(counts)+1)])


class DistributionTests(unittest.TestCase):
    def test_distributions_match_labelled_subsets(self):
        from collections import Counter
        from canopy import richness_counts
        for counts in itertools.product(range(4), repeat=3):
            items = [i for i, count in enumerate(counts) for _ in range(count)]
            for m in range(len(items)+1):
                ref = Counter(len(set(draw)) for draw in itertools.combinations(items, m))
                self.assertEqual(richness_counts(counts, m), ref)

    def test_joint_fixed_and_mixed(self):
        from canopy import rank_chances
        self.assertEqual(rank_chances([4], [1,1,1,1], 2), (1, 0, 0))
        self.assertEqual(rank_chances([1,1,1,1], [4], 2), (0, 0, 1))
        self.assertEqual(rank_chances([0], [0], 0), (0, 1, 0))
        self.assertEqual(rank_chances([3,1], [2,2], 2),
                         (Fraction(1,3), Fraction(1,2), Fraction(1,6)))

    def test_chance_cli_edge_cell(self):
        out = cli("chance", ROOT / "data/r08.csv", "--depth", 36, "--fraction")
        self.assertEqual(out.returncode, 0, out.stderr)
        row = list(csv.DictReader(StringIO(out.stdout)))[0]
        ps = [Fraction(row[key]) for key in ("fraction_lt", "fraction_eq", "fraction_gt")]
        self.assertEqual(sum(ps), 1)
        for p, ref in zip(ps, (.520605997, .162079784, .317314220)):
            self.assertAlmostEqual(float(p), ref, places=8)

    def test_two_changes_in_direction(self):
        out = cli("scan", ROOT / "examples/two_crossings.csv")
        self.assertEqual(out.returncode, 0, out.stderr)
        rows = list(csv.DictReader(StringIO(out.stdout)))
        self.assertEqual([(r["first_depth"], r["last_depth"], r["sign_a_b"]) for r in rows],
                         [("0","1","0"), ("2","4","1"), ("5","10","-1"), ("11","16","1")])
